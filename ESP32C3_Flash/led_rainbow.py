from neopixel import NeoPixel
import time

class NeoPixelRainbow():
    
    def __init__(self, neopixel: NeoPixel, brightness=0.0):
        self._np = neopixel
        self._buffer = [(0, 0, 0)] * len(neopixel)
        self._brightness = brightness
    
    def __getitem__(self, key):
        return self._buffer[key]

    def __setitem__(self, key, value):
        if isinstance(key, int):
            self._buffer[key] = tuple(value)
        elif isinstance(key, slice):
            self._buffer[key] = [tuple(color) for color in value]

    def __len__(self):
        return len(self._buffer)
    
    @property
    def n(self):
        return len(self._buffer)
    
    def _color(self, color):
        return tuple([round(c * self._brightness) for c in color])
    
    def wheel(self, pos):
        r, g, b = 0, 0, 0
        if pos < 0 or pos > 255:
            pass
        elif pos < 85:
            r, g, b = 255 - pos * 3, pos * 3, 0
        elif pos < 170:
            pos -= 85
            r, g, b = 0, 255 - pos * 3, pos * 3
        else:
            pos -= 170
            r, g, b = pos * 3, 0, 255 - pos * 3
        return (r, g, b)
    
    def fill(self, color):
        self[:] = [color] * self.n
        
    def clear(self, color):
        self.fill((0, 0, 0))

    def rainbowCycle(self, cycle=0):
        for i in range(len(self._buffer)):
            self[i] = self.wheel((round(i * 255 / self.n) + cycle) & 255)
            
    def rotate(self, clockwise=True):
        self[:] = (self[-1:] + self[:-1]) if clockwise else (self[1:] + self[:1])
    
    def write(self):
        for i in range(self.n):
            self._np[i] = self._color(self[i])
        self._np.write()