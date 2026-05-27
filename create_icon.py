"""Run once to generate Images/app.png"""
import struct, zlib, os

def make_png(size=32):
    def chunk(name, data):
        c = struct.pack('>I', len(data)) + name + data
        return c + struct.pack('>I', zlib.crc32(c[4:]) & 0xFFFFFFFF)

    # Gradient purple background + white "H"
    pixels = []
    for y in range(size):
        row = b'\x00'  # filter byte
        for x in range(size):
            # Background: purple gradient
            r = int(80 + (x / size) * 60)
            g = int(20 + (y / size) * 30)
            b = int(180 + (x / size) * 40)

            # Draw letter "H" in white
            cx, cy = size // 2, size // 2
            # Left vertical bar
            in_left  = (cx - 10 <= x <= cx - 5) and (cy - 10 <= y <= cy + 10)
            # Right vertical bar
            in_right = (cx + 5  <= x <= cx + 10) and (cy - 10 <= y <= cy + 10)
            # Crossbar
            in_bar   = (cx - 10 <= x <= cx + 10) and (cy - 2  <= y <= cy + 2)

            if in_left or in_right or in_bar:
                r, g, b = 255, 255, 255

            row += bytes([r, g, b, 255])
        pixels.append(row)

    raw = b''.join(pixels)
    compressed = zlib.compress(raw)

    png  = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', compressed)
    png += chunk(b'IEND', b'')
    return png

os.makedirs('Images', exist_ok=True)
with open('Images/app.png', 'wb') as f:
    f.write(make_png())
print('Images/app.png creado.')
