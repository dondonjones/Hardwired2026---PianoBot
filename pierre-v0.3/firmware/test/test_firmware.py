"""Runs the real firmware against a simulated Uno and chain of boards.

    python test/test_firmware.py        needs g++; no Uno, no other packages
"""
import ctypes
import os
import random
import subprocess
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))
import pierre_link as pl  # noqa: E402

BUILD = tempfile.mkdtemp()
FULL = 28000            # heat limit: 2000 ms * (16 - 2)


class Sim:
    _built = {}

    def __init__(self, rev=3, physical=7, seed=1, start_us=0.0, heat=0, cold=False, **defines):
        defines.setdefault("MAX_COILS_TOTAL", 8)       # tests need chords, whatever config.h says
        key = (rev, tuple(sorted(defines.items())))
        if key not in Sim._built:
            out = os.path.join(BUILD, f"sim{len(Sim._built)}.so")
            subprocess.run(["g++", "-std=c++14", "-O2", "-Wall", "-Wextra", "-shared", "-fPIC",
                            f"-DBOARD_REV={rev}", *[f"-D{k}={v}" for k, v in defines.items()],
                            "-I", f"{HERE}/mock", "-I", f"{HERE}/../include",
                            f"{HERE}/sim.cpp", "-o", out], check=True)
            lib = ctypes.CDLL(out)
            for f in ("sim_on_ms", "sim_min_off_ms", "sim_max_off_ms"):
                getattr(lib, f).restype = ctypes.c_double
            lib.sim_start.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_double, ctypes.c_int]
            lib.sim_run.argtypes = lib.sim_loop_cost.argtypes = [ctypes.c_double]
            Sim._built[key] = lib
        self.l = Sim._built[key]
        self.text = ""
        self.l.sim_start(physical, seed, start_us, cold)
        if heat is not None and not cold:
            self.l.sim_heat(heat)
            self.l.sim_restart()
        self.l.sim_clear_stats()

    def raw(self, data):
        self.l.sim_send(bytes(data), len(data))

    def note(self, ch, loud=127):
        self.raw(pl.message(pl.CMD_NOTE, ch, loud))

    def run(self, ms, alive=True):
        while ms > 0:
            if alive:
                self.raw(pl.message(pl.CMD_ALIVE))
            step = min(ms, 100)
            self.l.sim_run(step)
            ms -= step
        buf = ctypes.create_string_buffer(65536)
        n = self.l.sim_recv(buf, 65536)
        self.text += buf.raw[:n].decode("ascii")

    def lit(self):
        """Coils that had power at any time in the last 4 ms."""
        before = [self.l.sim_on_ms(c) for c in range(112)]
        self.run(4)
        return {c for c in range(112) if self.l.sim_on_ms(c) > before[c]}


class SafetyP1(unittest.TestCase):
    def test_01_random_coils_corrected(self):
        for rev in (2, 3):
            for seed in range(200):
                s = Sim(rev, 1, seed)
                s.l.sim_power12(0); s.run(5); s.l.sim_power12(1)     # USB first, then 12 V
                s.l.sim_clear_stats()
                s.run(20)
                self.assertEqual([s.l.sim_on_ms(c) for c in range(16)], [0] * 16)
                s.note(3); s.run(10)
                s.l.sim_noise()                                       # noise while playing
                s.run(1)
                self.assertEqual(s.lit(), {3})

    def test_02_extra_boards_controlled(self):
        for rev in (2, 3):
            for physical in (1, 2, 7):
                for seed in range(20):
                    s = Sim(rev, physical, seed)
                    s.note(5); s.run(20)
                    self.assertEqual(s.lit(), {5})

    def test_03_heat_limit_cannot_be_bypassed(self):
        for rev in (2, 3):
            s = Sim(rev)
            for _ in range(240):                                      # 4 repeats a second, 60 s
                s.note(0); s.run(249); s.note(0, 0); s.run(1)
            duty = s.l.sim_on_ms(0) / 60000
            print(f"\n  v0.{rev}: 60 s of repeats at 4 per second: coil powered {duty:.1%} of the time", end="")
            self.assertLess(duty, 0.125 + 2.0 / 60 + 0.01)            # long-term rate + one cold budget
            self.assertIn("HOT 0", s.text)
            self.assertIn("REFUSED hot 0", s.text)

    def test_03_restart_keeps_heat(self):
        s = Sim(2)
        s.note(0); s.run(1500)
        s.l.sim_restart(); s.l.sim_clear_stats()
        s.note(0); s.run(3000)
        self.assertLess(s.l.sim_on_ms(0), 600)

    def test_03_power_cut_assumes_half_heat(self):
        s = Sim(2, cold=True, heat=None)
        s.note(0); s.run(3000)
        self.assertAlmostEqual(s.l.sim_on_ms(0), 1000, delta=20)

    def test_04_watchdog(self):
        for rev in (2, 3):
            s = Sim(rev)
            s.note(0); s.run(30)
            self.assertTrue(s.lit())
            s.l.sim_freeze(); s.l.sim_clear_stats()
            s.run(300)
            self.assertEqual(s.l.sim_wdt(), 1)
            print(f"\n  v0.{rev}: coil stayed on {s.l.sim_on_ms(0):.1f} ms after a freeze", end="")
            self.assertLess(s.l.sim_on_ms(0), 260 if rev == 2 else 2)
            s.run(500)
            self.assertEqual(s.lit(), set())
            s.note(1); s.run(20)
            self.assertEqual(s.lit(), {1})

    def dropouts(self, **timer):
        """Times a v0.3 coil loses power by mistake during a 1.9 s full-power hold."""
        s = Sim(3, DIMMING=0, **timer)
        s.note(0); s.run(1900)
        return s.l.sim_rises(0) - 1

    def test_04_board_timer_holds(self):
        self.assertEqual(self.dropouts(), 0)
        self.assertEqual(self.dropouts(TIMER_US=1100, RETRIGGER_US=250), 0)       # worst part tolerances
        self.assertGreater(self.dropouts(TIMER_US=45000, RETRIGGER_US=4800), 0)   # first v0.3 parts: 100k, 1 uF

    def test_05_coil_limits(self):
        s = Sim(3)
        for c in range(112):
            s.note(c)
        s.run(300)
        self.assertLessEqual(s.l.sim_peak_power(), 8 * 16)
        self.assertGreaterEqual(s.text.count("REFUSED full"), 16)     # as many as the queue holds
        s = Sim(2)
        for c in range(112):
            s.note(c)
        s.run(300)
        self.assertEqual(s.l.sim_peak_on(), 8)
        s = Sim(2, MAX_COILS_TOTAL=30)
        for c in range(112):
            s.note(c)
        s.run(60)
        lit = s.lit()
        self.assertEqual(len(lit), 30)
        self.assertLessEqual(max(sum(c // 16 == b for c in lit) for b in range(7)), 8)

    def test_05_small_supply(self):
        for rev, play in ((2, 2), (3, 3)):                             # loudest 4-note chord
            s = Sim(rev, MAX_COILS_TOTAL=2)
            for c in (0, 4, 7, 20):
                s.note(c)
            s.run(300)
            self.assertEqual(len(s.lit()), play)
            self.assertEqual(s.text.count("REFUSED full"), 4 - play)
            self.assertLessEqual(s.l.sim_peak_power(), 2 * 16)

    def test_05_full_chord_change(self):
        """8 keys released and 8 new ones struck in the same instant all sound."""
        s = Sim(3)
        for c in range(8):
            s.note(c)
        s.run(200)
        for c in range(8):
            s.note(c, 0); s.note(c + 8)
        s.run(60)
        self.assertEqual(s.lit(), set(range(8, 16)))
        self.assertNotIn("REFUSED", s.text)


class PlayingP2(unittest.TestCase):
    def test_06_damaged_messages(self):
        rng = random.Random(1)
        for trial in range(300):
            s = Sim(3)
            m = bytearray(pl.message(pl.CMD_NOTE, 9, 100))
            kind = trial % 3
            if kind == 0:
                m.insert(rng.randrange(5), rng.randrange(256))
            elif kind == 1:
                del m[rng.randrange(4)]
            else:
                m[rng.randrange(4)] ^= 1 << rng.randrange(8)
            s.raw(m)
            s.note(20); s.run(20)
            self.assertIn(20, s.lit())                               # the next note always works
            self.assertLessEqual(s.lit(), {9, 20})                   # and no wrong key plays
            self.assertIn("BAD", s.text)

    def test_06_old_program_is_harmless(self):
        s = Sim(3)
        for c in range(13):
            s.raw([c, 1])
        s.run(50)
        self.assertEqual(s.lit(), set())
        self.assertIn("BAD", s.text)

    def test_07_repeats_release_the_key(self):
        for rev in (2, 3):
            s = Sim(rev)
            s.note(0)
            s.run(200)
            s.l.sim_clear_stats()
            s.note(0, 0); s.note(0)                                   # off and on together
            s.run(100)
            self.assertGreaterEqual(s.l.sim_max_off_ms(0), 38)
            self.assertLess(s.l.sim_max_off_ms(0), 46)
            self.assertEqual(s.lit(), {0})

    def test_07_short_note_still_sounds(self):
        s = Sim(2)
        s.note(0); s.note(0, 0); s.run(200)
        self.assertAlmostEqual(s.l.sim_on_ms(0), 40, delta=3)

    def test_08_hold_power(self):
        s = Sim(3)
        s.note(0); s.run(100); s.l.sim_clear_stats(); s.run(1000)
        self.assertAlmostEqual(s.l.sim_on_ms(0) / 1000, 6 / 16, delta=0.01)
        s = Sim(2)
        s.note(0); s.run(100); s.l.sim_clear_stats(); s.run(1000)
        self.assertAlmostEqual(s.l.sim_on_ms(0) / 1000, 1, delta=0.001)


class RecommendedP3(unittest.TestCase):
    def test_09_long_notes(self):
        for rev, low, high in ((2, 1.95, 2.05), (3, 6, 7)):
            s = Sim(rev)
            s.note(0)
            t = 0
            while "HOT" not in s.text and t < 20000:
                s.run(50); t += 50
            print(f"\n  v0.{rev}: longest hold from cold {t / 1000:.1f} s", end="")
            self.assertTrue(low <= t / 1000 <= high)

    def test_11_loudness(self):
        shares = []
        for loud in (1, 32, 64, 96, 127):
            s = Sim(3)
            s.note(0, loud); s.run(40)
            shares.append(s.l.sim_on_ms(0) / 40)
        print("\n  strike power for loudness 1, 32, 64, 96, 127:", [round(x, 2) for x in shares], end="")
        self.assertEqual(shares, sorted(shares))
        self.assertLess(shares[0], 0.65)
        self.assertGreater(shares[-1], 0.9)

    def test_12_stop_and_lost_link(self):
        for rev in (2, 3):
            s = Sim(rev)
            for c in range(5):
                s.note(c)
            s.run(60)
            s.raw(pl.message(pl.CMD_STOP)); s.run(2)
            self.assertEqual(s.lit(), set())
            s.note(0); s.run(60); s.l.sim_clear_stats()
            s.run(600, alive=False)
            self.assertIn("LINK lost", s.text)
            s.l.sim_clear_stats(); s.run(100, alive=False)
            self.assertEqual(s.l.sim_on_ms(0), 0)

    def test_15_switching_is_spread(self):
        for rev in (2, 3):
            s = Sim(rev, 1)
            for c in range(8):
                s.note(c)
            s.run(300)
            for c in range(8):
                s.note(c, 0)
            s.run(100)
            # dimmed coils: one may switch off as another switches on
            self.assertLessEqual(s.l.sim_peak_edges(), 1 if rev == 2 else 2)

    def test_16_no_startup_blip(self):
        for rev in (2, 3):
            for seed in range(50):
                s = Sim(rev, 7, seed)
                s.l.sim_restart()
                self.assertEqual([s.l.sim_rises(c) for c in range(112)], [0] * 112)


class Regression(unittest.TestCase):
    def test_every_channel(self):
        for rev in (2, 3):
            s = Sim(rev, MAX_COILS_TOTAL=30)
            for c in range(112):
                s.note(c); s.run(10)
                self.assertEqual(s.lit(), {c})
                s.note(c, 0); s.run(60)
                self.assertEqual(s.lit(), set())

    def test_clock_wrap(self):
        for start in (2**32 - 3e6, (2**32 - 2500) * 1000.0):          # micros(), then millis()
            s = Sim(2, start_us=start)
            s.note(0); s.run(5000)
            self.assertAlmostEqual(s.l.sim_on_ms(0), 2000, delta=10)
            s.run(9000)
            s.note(1); s.run(50)
            self.assertEqual(s.lit(), {1})

    def test_running_late_does_not_cheat_heat(self):
        s = Sim(2)
        s.l.sim_loop_cost(5000)                                       # 20 times too slow
        s.note(0); s.run(6000)
        self.assertLess(s.l.sim_on_ms(0), 2150)
        self.assertIn("LATE", s.text)

    def test_random_playing(self):
        rng = random.Random(7)
        for rev in (2, 3):
            s = Sim(rev)
            down = set()
            for _ in range(3000):
                c = rng.randrange(112)
                if c in down:
                    down.discard(c); s.note(c, 0)
                elif len(down) < 8:
                    down.add(c); s.note(c, rng.randrange(1, 128))
                s.run(rng.randrange(1, 60))
            for c in list(down):
                s.note(c, 0)
            s.run(200)
            self.assertEqual(s.lit(), set())
            self.assertLessEqual(s.l.sim_peak_power(), 8 * 16)
            self.assertGreaterEqual(min(s.l.sim_min_off_ms(c) for c in range(112)), 38 if rev == 2 else 0)
            self.assertNotIn("BAD", s.text)
            self.assertNotIn("LATE", s.text)

    def test_bad_settings_do_not_build(self):
        for bad in ({"NUM_BOARDS": 16}, {"NUM_BOARDS": 0}):            # issue 17
            r = subprocess.run(["g++", "-std=c++14", "-fsyntax-only", *[f"-D{k}={v}" for k, v in bad.items()],
                                "-I", f"{HERE}/mock", "-I", f"{HERE}/../include", f"{HERE}/../src/main.cpp"],
                               capture_output=True, text=True)
            self.assertIn("NUM_BOARDS must be", r.stderr)


class FakePort:
    """A serial port with the simulated Uno on the other end, in real time."""

    def __init__(self, sim, restart=True):
        self.sim, self.lock, self.out = sim, threading.Lock(), b""
        self.spoil, self.closed, self.dead = 0, False, False
        self.opened, self.first_write, self.said_ready = time.monotonic(), None, False
        if restart:
            sim.l.sim_restart()
        self.last = time.monotonic()

    def _catch_up(self):
        t = time.monotonic()
        self.sim.l.sim_run((t - self.last) * 1000)
        self.last = t
        buf = ctypes.create_string_buffer(4096)
        n = self.sim.l.sim_recv(buf, 4096)
        self.out += buf.raw[:n]

    @property
    def in_waiting(self):
        with self.lock:
            self._catch_up()
            return len(self.out)

    def read(self, n):
        if self.dead:
            raise OSError("unplugged")
        time.sleep(0.005)
        with self.lock:
            self._catch_up()
            got, self.out = self.out[:n], self.out[n:]
            self.said_ready |= b"\n" in got
            return got

    def write(self, data):
        if self.dead:
            raise OSError("unplugged")
        with self.lock:
            self._catch_up()
            if self.first_write is None:
                self.first_write = time.monotonic() - self.opened
                self.quiet_start = self.said_ready or self.first_write > 2.4
            if self.spoil:
                self.spoil -= 1
                data = data[1:]
            self.sim.raw(data)

    def flush(self):
        time.sleep(0.02)
        self.in_waiting

    def close(self):
        self.closed = True


class ComputerSide(unittest.TestCase):
    def link(self, **kw):
        sim = Sim(3)
        port = FakePort(sim, **kw)
        said = []
        return sim, port, said, pl.PierreLink("fake", said.append, port)

    def lit(self, port):
        with port.lock:
            port._catch_up()
            before = [port.sim.l.sim_on_ms(c) for c in range(112)]
            port.sim.l.sim_run(4.0)
            return {c for c in range(112) if port.sim.l.sim_on_ms(c) > before[c]}

    def test_10_waits_for_ready(self):
        for restart in (True, False):
            sim, port, said, link = self.link(restart=restart)
            self.assertEqual(link.info["boards"], "7")
            self.assertEqual(said, [])
            link.note_on(4); time.sleep(0.05)
            self.assertEqual(self.lit(port), {4})
            time.sleep(1.0)                                            # alive signal keeps it held
            self.assertEqual(self.lit(port), {4})
            link.close()
            self.assertEqual(self.lit(port), set())
            self.assertTrue(port.closed)
            self.assertTrue(port.quiet_start)                          # quiet for the bootloader

    def test_06_lost_release_is_repaired(self):
        sim, port, said, link = self.link()
        link.note_on(4); link.note_on(6); time.sleep(0.1)
        port.spoil = 1
        link.note_off(4); time.sleep(0.4)
        self.assertEqual(self.lit(port), {6})
        self.assertTrue(any(x.startswith("BAD") for x in said))
        link.close()

    def test_unplugged(self):
        sim, port, said, link = self.link()
        port.dead = True
        time.sleep(0.2)
        with self.assertRaises(ConnectionError):
            link.note_on(1)
        link.close()

    def test_bad_channel(self):
        sim, port, said, link = self.link()
        for c in (-1, 112):
            with self.assertRaises(ValueError):
                link.note_on(c)
        link.close()

    def test_no_uno(self):
        class Silent:
            in_waiting = 0
            def read(self, n): time.sleep(0.01); return b""
            def write(self, d): pass
            def close(self): pass
        old, pl.READY_TIMEOUT = pl.READY_TIMEOUT, 0.2
        try:
            with self.assertRaises(TimeoutError):
                pl.PierreLink("fake", _serial=Silent())
        finally:
            pl.READY_TIMEOUT = old


if __name__ == "__main__":
    unittest.main(verbosity=2)  # add a class or test name to run only that part
