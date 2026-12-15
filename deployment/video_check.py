"""Bounded MP4 metadata inspection. Does not decode frames or assess content."""


class _Movie:
    """Walk bounded ISO BMFF boxes. Skip media payloads by seeking."""

    def __init__(self, stream):
        self.stream = stream
        self.remaining = 12000

    def read(self, offset, size, end):
        if offset < 0 or offset + size > end or size > 128:
            raise ValueError
        self.stream.seek(offset)
        data = self.stream.read(size)
        if len(data) != size:
            raise ValueError
        return data

    def number(self, box, relative, size=4):
        start, end = box
        return int.from_bytes(self.read(start + relative, size, end), "big")

    def boxes(self, parent):
        pos, end = parent
        result = {}
        while pos < end:
            self.remaining -= 1
            if self.remaining < 0:
                raise ValueError
            header = self.read(pos, 8, end)
            size = int.from_bytes(header[:4], "big")
            payload = pos + 8
            if size == 1:
                size = self.number((payload, end), 0, 8)
                payload += 8
            elif size == 0:
                size = end - pos
            if pos + size < payload or pos + size > end:
                raise ValueError
            result.setdefault(header[4:], []).append((payload, pos + size))
            pos += size
        return result

    @staticmethod
    def one(boxes, tag):
        box, = boxes.get(tag, ())
        return box

    def ticks(self, box, track=False):
        version = self.number(box, 0, 1)
        if version not in (0, 1):
            raise ValueError
        width = 4 + 4 * version
        offset = 4 + 2 * width
        duration = self.number(box, offset + (8 if track else 4), width)
        if duration in (0, 2 ** (width * 8) - 1):
            raise ValueError
        return offset, duration

    def check_sample(self, media, extents):
        # The first chunk must reference real bytes in an mdat box.
        info = self.boxes(self.one(media, b'minf'))
        table = self.boxes(self.one(info, b'stbl'))
        sizes = self.one(table, b'stsz')
        count = self.number(sizes, 8)
        fixed = self.number(sizes, 4)
        first = fixed or self.number(sizes, 12)
        if not count or not first or (not fixed and sizes[1] - sizes[0] < 12 + count * 4):
            raise ValueError
        offsets, = table.get(b'stco', []) + table.get(b'co64', [])
        width = 8 if b'co64' in table else 4
        chunks = self.number(offsets, 4)
        pos = self.number(offsets, 8, width)
        if not chunks or offsets[1] - offsets[0] < 8 + chunks * width:
            raise ValueError
        if not any(start <= pos and pos + first <= end for start, end in extents):
            raise ValueError

    def inspect(self):
        root = self.boxes((0, self.stream.seek(0, 2)))
        self.number(self.one(root, b'ftyp'), 4)
        movie = self.boxes(self.one(root, b'moov'))
        if b'moof' in root or b'mvex' in movie:
            raise ValueError
        header = self.one(movie, b'mvhd')
        offset, ticks = self.ticks(header)
        scale = self.number(header, offset)
        if not scale:
            raise ValueError
        durations = []
        for track in movie.get(b'trak', []):
            parts = self.boxes(track)
            media = self.boxes(self.one(parts, b'mdia'))
            handler = self.one(media, b'hdlr')
            if self.read(handler[0] + 8, 4, handler[1]) != b'vide':
                continue
            tkhd = self.one(parts, b'tkhd')
            base, duration = self.ticks(tkhd, track=True)
            # tkhd uses 16.16 fixed point presentation dimensions.
            width = self.number(tkhd, base + 64 + (base - 12) // 2) >> 16
            height = self.number(tkhd, base + 68 + (base - 12) // 2) >> 16
            if not width or not height:
                raise ValueError
            self.check_sample(media, root.get(b'mdat', []))
            durations.append((duration / scale, width, height))
        if not durations:
            raise ValueError
        return ticks / scale, max(durations)


def inspect_video(path: str, expected: int) -> dict:
    """Compare movie and longest video-track durations to the agreed seconds."""
    report = dict(status='unverified', duration=None, width=None, height=None,
                  reason='Could not verify this MP4. Upload a complete, non-fragmented MP4 with a video track.')
    if type(expected) is not int or expected <= 0 or expected > 86400:
        report['reason'] = 'Choose a valid target duration in seconds.'
        return report
    try:
        with open(path, 'rb') as stream:
            duration, (video, width, height) = _Movie(stream).inspect()
    except (ValueError, TypeError, OSError, OverflowError):
        return report
    report.update(duration=round(duration, 3), width=width, height=height)
    if abs(duration - expected) > 0.5 or abs(video - expected) > 0.5:
        report.update(status='revision', reason=(
            f'Expected {expected}s. The movie is {duration:.2f}s and its longest video track is {video:.2f}s. '
            'Adjust the length to within 0.5s of the target.'))
    else:
        report.update(status='pass', reason=(
            f'MP4 metadata matches the {expected}s target within 0.5s. '
            'Review playback and content separately.'))
    return report
