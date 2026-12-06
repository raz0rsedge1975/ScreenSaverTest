#!/usr/bin/env python3
"""Particle Saver - Python/pygame port of the JavaFX "PhysX" screen saver (ScreenSaverTest).

Controls (normal mode):
    right click         add 1000 particles at the mouse (up to 40000)
    left drag           move the attractor
    left click          the attractor jumps to a random spot every 5 seconds (started once)
    ESC / Q             quit

Windows screen saver mode (rename the .exe to .scr):
    /s                  run as screen saver: particles start on their own, any key/click/mouse move ends it
    /c, /p              settings / preview: nothing to configure, exits at once
    --saver             same as /s (for testing on Linux)
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

import numpy as np

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame  # noqa: E402  (after the env var that hides pygame's banner)


# ----------------------------------------------------------------------------------------------- settings
@dataclass(frozen=True)
class Settings:
    fps: int = 40                       # Java: Timeline every 25 ms
    max_particles: int = 40000
    particles_per_click: int = 1000
    gravity: float = 250.0              # Particle.attracted(): g
    dist_sq_min: float = 100.0          # Particle.constrain()
    dist_sq_max: float = 400.0
    start_speed: float = 10.0           # Particle.detVel(): vel_strength
    bounce: float = -0.3                # Vector.touchObject()
    edge_low: float = 20.0              # Particle.update(): <= 20 bounces
    edge_high: float = 10.0             # Particle.update(): >= size - 10 bounces
    wander_ms: int = 5000               # attractor jumps every 5 s
    fade_divisor: int = 10              # black with alpha 0.9 over the last frame -> keep 1/10
    saver_particles: int = 20000        # particles a screen-saver run starts with
    saver_move_tolerance: int = 10      # mouse jitter (px) a screen-saver run ignores


# ----------------------------------------------------------------------------------------------- screen
@dataclass(frozen=True)
class Monitor:
    x: int
    y: int
    width: int
    height: int


class ScreenDetector:
    """Finds the monitor the mouse pointer is on (Windows) and its real resolution in physical pixels.
    Elsewhere (Linux, WSLg) it uses the first display pygame reports."""

    def __init__(self) -> None:
        self._is_windows = sys.platform == "win32"
        if self._is_windows:
            self._make_dpi_aware()

    @staticmethod
    def _make_dpi_aware() -> None:
        # without this, Windows reports a scaled resolution (e.g. 1707x960 instead of 2560x1440 at 150 %)
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)      # per-monitor aware (Windows 8.1+)
        except (AttributeError, OSError):
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except (AttributeError, OSError):
                pass

    def detect(self) -> Monitor:
        if self._is_windows:
            monitor = self._monitor_under_cursor_windows()
            if monitor is not None:
                return monitor
        return self._first_display()

    @staticmethod
    def _monitor_under_cursor_windows() -> Monitor | None:
        import ctypes
        from ctypes import wintypes

        class MONITORINFO(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                        ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

        try:
            user32 = ctypes.windll.user32
            user32.MonitorFromPoint.argtypes = [wintypes.POINT, wintypes.DWORD]
            user32.MonitorFromPoint.restype = wintypes.HMONITOR
            user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(MONITORINFO)]

            point = wintypes.POINT()
            if not user32.GetCursorPos(ctypes.byref(point)):
                return None
            hmon = user32.MonitorFromPoint(point, 2)              # MONITOR_DEFAULTTONEAREST
            info = MONITORINFO()
            info.cbSize = ctypes.sizeof(MONITORINFO)
            if not user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
                return None
            r = info.rcMonitor
            return Monitor(r.left, r.top, r.right - r.left, r.bottom - r.top)
        except (AttributeError, OSError):
            return None

    @staticmethod
    def _first_display() -> Monitor:
        pygame.display.init()
        sizes = pygame.display.get_desktop_sizes()
        width, height = sizes[0] if sizes else (1280, 720)
        return Monitor(0, 0, width, height)


# ----------------------------------------------------------------------------------------------- domain
class Attractor:
    COLOR = (20, 20, 30)                # Attractor.draw(): rgb(20,20,30)
    SIZE = 10

    def __init__(self, x: float, y: float) -> None:
        self.pos = np.array([x, y], dtype=np.float64)

    def move_to(self, x: float, y: float) -> None:
        self.pos[:] = (x, y)

    def jump_randomly(self, width: int, height: int, rng: np.random.Generator) -> None:
        self.move_to(rng.uniform(0, width), rng.uniform(0, height))

    def draw(self, surface: pygame.Surface) -> None:
        r = self.SIZE // 2
        pygame.draw.circle(surface, self.COLOR, (int(self.pos[0]) + r, int(self.pos[1]) + r), r)


class ParticleSwarm:
    """All particles as numpy arrays: the same physics as Particle.java, for 40000 particles at 40 FPS."""

    def __init__(self, settings: Settings, rng: np.random.Generator) -> None:
        self.s = settings
        self.rng = rng
        self.count = 0
        self.pos = np.zeros((settings.max_particles, 2))
        self.vel = np.zeros((settings.max_particles, 2))
        self.acc = np.zeros((settings.max_particles, 2))

    def spawn(self, x: float, y: float, amount: int) -> int:
        """Adds up to `amount` particles at (x, y), as long as the limit allows a whole batch (like the Java version)."""
        if self.count + amount > self.s.max_particles:
            return 0
        sl = slice(self.count, self.count + amount)
        self.pos[sl] = (x, y)
        v = self.s.start_speed
        self.vel[sl] = self.rng.uniform(-v, v, size=(amount, 2))
        self.acc[sl] = 0.0
        self.count += amount
        return amount

    def update(self, width: int, height: int, attractor: Attractor) -> None:
        n = self.count
        if n == 0:
            return
        pos, vel, acc, s = self.pos[:n], self.vel[:n], self.acc[:n], self.s

        pos += vel
        # every edge a particle is past flips and damps the whole velocity once (Vector.touchObject)
        x, y = pos[:, 0], pos[:, 1]
        hits = ((x <= s.edge_low).astype(np.int8) + (x >= width - s.edge_high)
                + (y <= s.edge_low) + (y >= height - s.edge_high))
        if hits.any():
            vel *= np.power(s.bounce, hits)[:, None]
        vel += acc

        # attraction: direction to the attractor with magnitude g / clamp(distance^2)
        direction = attractor.pos - pos
        dist_sq = np.einsum("ij,ij->i", direction, direction)
        strength = s.gravity / np.clip(dist_sq, s.dist_sq_min, s.dist_sq_max)
        dist = np.sqrt(dist_sq)
        scale = np.divide(strength, dist, out=np.zeros_like(dist), where=dist > 0)
        np.multiply(direction, scale[:, None], out=acc)

    def random_colors(self) -> np.ndarray:
        """A new random colour per particle and frame, as in Particle.draw(): r 0-54, g 0-14, b 0-255."""
        n = self.count
        colors = np.empty((n, 3), dtype=np.uint8)
        colors[:, 0] = self.rng.integers(0, 55, n)
        colors[:, 1] = self.rng.integers(0, 15, n)
        colors[:, 2] = self.rng.integers(0, 256, n)
        return colors


# ----------------------------------------------------------------------------------------------- drawing
class Renderer:
    """Keeps the picture as a numpy array: fades it, plots the particles as 4x4 dots, then shows it."""

    # pixels of a 4x4 oval (a 4x4 square without its corners)
    DOT = [(1, 0), (2, 0), (0, 1), (1, 1), (2, 1), (3, 1), (0, 2), (1, 2), (2, 2), (3, 2), (1, 3), (2, 3)]
    TEXT_COLOR = (150, 150, 170)

    def __init__(self, surface: pygame.Surface, settings: Settings, show_counter: bool) -> None:
        self.surface = surface
        self.s = settings
        self.show_counter = show_counter
        self.canvas = np.zeros((surface.get_width(), surface.get_height(), 3), dtype=np.uint8)
        pygame.font.init()
        self.font = pygame.font.Font(None, 22)          # pygame's built-in font: nothing to bundle

    def draw(self, swarm: ParticleSwarm, attractor: Attractor) -> None:
        canvas = self.canvas
        np.floor_divide(canvas, self.s.fade_divisor, out=canvas)      # trail: black, alpha 0.9

        if swarm.count:
            width, height = canvas.shape[0], canvas.shape[1]
            xi = swarm.pos[:swarm.count, 0].astype(np.int64)
            yi = swarm.pos[:swarm.count, 1].astype(np.int64)
            colors = swarm.random_colors()
            for dx, dy in self.DOT:
                px, py = xi + dx, yi + dy
                inside = (px >= 0) & (px < width) & (py >= 0) & (py < height)
                canvas[px[inside], py[inside]] = colors[inside]

        pygame.surfarray.blit_array(self.surface, canvas)
        attractor.draw(self.surface)
        if self.show_counter:
            label = self.font.render(f"Particles: {swarm.count}", True, self.TEXT_COLOR)
            self.surface.blit(label, (20, 12))
        pygame.display.flip()


# ----------------------------------------------------------------------------------------------- input
class InputHandler:
    """Turns pygame events into actions on the swarm and the attractor."""

    WANDER_EVENT = pygame.USEREVENT + 1

    def __init__(self, app: "ScreenSaverApp", saver_mode: bool) -> None:
        self.app = app
        self.saver_mode = saver_mode
        self.wandering = False
        self.start_mouse: tuple[int, int] | None = None

    def start_wandering(self) -> None:
        if not self.wandering:                          # only once: no timers piling up
            self.wandering = True
            self.app.attractor.jump_randomly(self.app.width, self.app.height, self.app.rng)
            pygame.time.set_timer(self.WANDER_EVENT, self.app.settings.wander_ms)

    def handle(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.app.running = False
        elif event.type == self.WANDER_EVENT:
            self.app.attractor.jump_randomly(self.app.width, self.app.height, self.app.rng)
        elif self.saver_mode:
            self._handle_saver(event)
        else:
            self._handle_interactive(event)

    def _handle_saver(self, event: pygame.event.Event) -> None:
        if event.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN, pygame.MOUSEWHEEL):
            self.app.running = False
        elif event.type == pygame.MOUSEMOTION:
            if self.start_mouse is None:
                self.start_mouse = event.pos
                return
            dx, dy = event.pos[0] - self.start_mouse[0], event.pos[1] - self.start_mouse[1]
            if max(abs(dx), abs(dy)) > self.app.settings.saver_move_tolerance:
                self.app.running = False

    def _handle_interactive(self, event: pygame.event.Event) -> None:
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q):
            self.app.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self.start_wandering()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self.app.swarm.spawn(*event.pos, self.app.settings.particles_per_click)
        elif event.type == pygame.MOUSEMOTION and event.buttons[0]:
            self.app.attractor.move_to(*event.pos)


# ----------------------------------------------------------------------------------------------- command line
class LaunchOptions:
    """Reads the Windows screen-saver switches: /s run, /c settings, /p preview (also /c:1234, /p 1234)."""

    def __init__(self, argv: list[str]) -> None:
        first = argv[1].lower() if len(argv) > 1 else ""
        self.saver = first.startswith("/s") or first in ("-s", "--saver")
        self.exit_at_once = first.startswith("/c") or first.startswith("/p")


# ----------------------------------------------------------------------------------------------- app
class ScreenSaverApp:
    def __init__(self, saver_mode: bool = False, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self.saver_mode = saver_mode
        self.rng = np.random.default_rng()

        monitor = ScreenDetector().detect()
        # a borderless window exactly on that monitor: no resolution switch, right monitor
        os.environ["SDL_VIDEO_WINDOW_POS"] = f"{monitor.x},{monitor.y}"
        pygame.display.init()
        self.surface = pygame.display.set_mode((monitor.width, monitor.height), pygame.NOFRAME)
        pygame.display.set_caption("Particle Saver")
        self.width, self.height = self.surface.get_size()

        self.attractor = Attractor(self.width / 2, self.height / 2)
        self.swarm = ParticleSwarm(self.settings, self.rng)
        self.renderer = Renderer(self.surface, self.settings, show_counter=not saver_mode)
        self.input = InputHandler(self, saver_mode)
        self.clock = pygame.time.Clock()
        self.running = True

        if saver_mode:
            pygame.mouse.set_visible(False)
            self._seed_saver()

    def _seed_saver(self) -> None:
        """A screen saver gets no clicks: start with particles in a few random spots and a wandering attractor."""
        per_spot = self.settings.particles_per_click
        for _ in range(self.settings.saver_particles // per_spot):
            self.swarm.spawn(self.rng.uniform(0, self.width), self.rng.uniform(0, self.height), per_spot)
        self.input.start_wandering()

    def run(self, max_frames: int | None = None) -> None:
        frames = 0
        while self.running:
            for event in pygame.event.get():
                self.input.handle(event)
            self.swarm.update(self.width, self.height, self.attractor)
            self.renderer.draw(self.swarm, self.attractor)
            self.clock.tick(self.settings.fps)
            frames += 1
            if max_frames is not None and frames >= max_frames:
                break
        pygame.quit()


def main() -> int:
    options = LaunchOptions(sys.argv)
    if options.exit_at_once:
        return 0
    ScreenSaverApp(saver_mode=options.saver).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
