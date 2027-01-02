"""The rows of the window: the real program in a session of the real display server without a screen. A file of steps is the user's hands.
What is looked at is the file, what a program is told that starts then, and the picture. Used by tools/check-rows."""
import ctypes
import itertools
import os
import re
import shutil
import signal
import stat
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OPEN = "wait windows 1\nwait title Settings\npause 500\n"
# From the list of pages to the first control of a page, and back to the list.
IN, BACK = "key tab\npause 100\n", "key shift+tab\npause 100\n"
DOWN, UP, RIGHT, LEFT = (f"key {k}\npause 400\n" for k in ("down", "up", "right", "left"))


class Wrong(Exception):
    pass


def is_(got, want):
    if got != want:
        raise Wrong(f"{got!r}, not {want!r}")


class Home:
    """A person of our own with a home, and a session for them."""

    def __init__(self, root):
        self.server, self.steady = (root / ".work/server" / x for x in ("horizon-headless", "horizon-steady"))
        self.program, self.icons = root / ".work/settings/settings", root / ".deps/timber/icons/set"
        self.library = root / ".work/rows/window/faults.so"
        # A socket's path must be short.
        self.dir = Path(os.path.realpath(tempfile.mkdtemp(prefix="st-", dir="/tmp")))
        self.home, self.etc, self.run_ = (self.dir / x for x in ("home", "etc", "run"))
        for d in (self.home, self.etc, self.run_):
            d.mkdir()
        user, group = os.getuid(), os.getgid()
        (self.etc / "passwd").write_text(f"ada:x:{user}:{group}:Ada:{self.home}:/bin/sh\n")
        (self.etc / "group").write_text(f"own:x:{group}:\n")
        (self.etc / "login.defs").write_text("ENV_PATH PATH=/usr/bin:/bin\n")
        mine = self.run_ / str(user)
        mine.mkdir()
        mine.chmod(0o700)
        self.socket = mine / "horizon" / "display-1"
        self.folder = self.home / ".config" / "aurora"
        self.file = self.folder / "settings"

    def write(self, text, mode=0o600):
        self.folder.mkdir(parents=True, exist_ok=True)
        self.file.write_bytes(text if isinstance(text, bytes) else text.encode())
        self.file.chmod(mode)

    def text(self):
        return self.file.read_text()

    def command(self, steps, *options, program=None):
        """The server with the program in its session. `steps` may have {at} for this directory."""
        scenario = self.dir / "steps"
        scenario.write_text("limit 20000\n" + steps.replace("{at}", str(self.dir)))
        script = program or f"TIMBER_ICONS='{self.icons}' exec '{self.program}' 2>'{self.dir}/said'"
        return [self.server, "--scenario", scenario, *options, "--session", "ada", "--accounts", self.etc, self.run_, "--", "/bin/sh", "-c", script]

    def start(self, steps, *options, **more):
        return subprocess.Popen(self.command(steps, *options, **more), env={"PATH": "/usr/bin:/bin", "HOME": "/"}, cwd="/", stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def end(self, p, code=0):
        try:
            out, _ = p.communicate(timeout=90)
        except subprocess.TimeoutExpired:
            p.send_signal(signal.SIGTERM)
            p.communicate(timeout=20)
            raise Wrong("the session did not end")
        if p.returncode != code:
            raise Wrong(f"status {p.returncode}: {out[-500:]} {self.said()[-300:]}")
        return out

    def play(self, steps, *options, code=0, **more):
        return self.end(self.start(steps, *options, **more), code)

    def use(self, steps, *options):
        """The same with the program opened first and closed last."""
        return self.play(OPEN + steps + "close\nwait exit 0\n", *options)

    def said(self):
        at = self.dir / "said"
        return at.read_text() if at.exists() else ""

    def rows(self, name):
        """A saved screen, as rows of colors."""
        lines = (self.dir / name).read_text().splitlines()
        out = []
        for line in lines[1:]:
            row = []
            for run in line.split():
                n, c = run.split("*") if "*" in run else (1, run)
                row += [c] * int(n)
            out.append(row)
        return out

    def light(self, name):
        """Whether most of the window's ground is light."""
        rows = self.rows(name)
        seen = [c for row in rows[300:500:10] for c in row[500:800:10]]
        return sum(int(c[:2], 16) > 128 for c in seen) > len(seen) // 2

    def shots(self, look, scale):
        """The two pages that are the same everywhere, at the size that the window wishes for: {page: (what the screen shows, where the
        window's corner is)}. The corner is where the pointer's tip stands when it is put to the window's first point."""
        self.write(f"look = {look}\n")
        size = f"{640 * scale} {420 * scale}"
        away = f"screen {1280 * scale - 1} {800 * scale - 1}\npause 300\n"
        self.use(f"{away}resize {size}\nwait size {size}\npause 400\nsave {{at}}/appearance\npoint 0 0\npause 300\nsave {{at}}/tip\n{away}" + DOWN
                 + "save {at}/keyboard\n", "--screen", f"{1280 * scale}x{800 * scale}", "--scale", f"{scale}/1")
        a, b = self.rows("appearance"), self.rows("tip")
        apart = [(x, y) for y, (r, s) in enumerate(zip(a, b)) if r != s for x in range(len(r)) if r[x] != s[x]]
        corner = min(x for x, _ in apart), min(y for _, y in apart)
        return {page: (self.rows(page), corner) for page in ("appearance", "keyboard")}

    def switches(self, pid):
        """How often any thread of the process was switched away from since it began. One that wakes up is so once more when it sleeps."""
        if sys.platform == "darwin":
            # proc_pidinfo with PROC_PIDTASKINFO: six numbers of 64 bits, then twelve of 32, of which the ninth is pti_csw.
            room = ctypes.create_string_buffer(96)
            got = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo(pid, 4, ctypes.c_uint64(0), room, 96)
            return struct.unpack("6Q12i", room.raw)[14] if got == 96 else -1
        states = [x.read_text() for x in Path(f"/proc/{pid}/task").glob("*/status")]
        return sum(int(x) for s in states for x in re.findall(r"^(?:non)?voluntary_ctxt_switches:\s+(\d+)$", s, re.M))

    def gone(self):
        shutil.rmtree(self.dir, ignore_errors=True)


SAVE = "save {at}/"
GOLDENS = Path(__file__).resolve().parent / "goldens"
# The server cuts the lower corners of a window round. In points, and no less than the theme has.
ROUND = 20


def cut(rows, corner, scale):
    """The window out of the screen."""
    x, y = corner
    return [row[x:x + 640 * scale] for row in rows[y:y + 420 * scale]]


def written(rows):
    """As the server writes a picture."""
    return f"px {len(rows[0])} {len(rows)}\n" + "".join(" ".join(c if n == 1 else f"{n}*{c}" for c, n in ((c, len(list(g))) for c, g in itertools.groupby(r)))
                                                        + "\n" for r in rows)


def look(d):
    """Press Dark to Light with the keyboard alone: it is saved, the window turns light, and the next session starts light."""
    d.write("# mine\nlook = dark\nscale = 1\n")
    d.use(SAVE + "before\n" + IN + LEFT + "pause 600\n" + SAVE + "after\n")
    is_((d.text(), d.light("before"), d.light("after")), ("# mine\nlook = light\nscale = 1\n", False, True))
    d.use(SAVE + "next\n")
    is_(d.light("next"), True)


def new_file(d):
    """Without a file nothing is there until something is changed."""
    d.use("pause 200\n")
    is_(d.folder.exists(), False)
    d.use(IN + LEFT)
    is_((d.text(), stat.S_IMODE(d.file.stat().st_mode)), ("look = light\n", 0o600))


def repeat(d):
    """Both times of repeat, by the keyboard: what is saved is what the desktop then goes by."""
    d.write("glade.view = icons\n")
    d.use(DOWN + IN + RIGHT + IN + LEFT)
    is_(d.text(), "glade.view = icons\nrepeat_delay = 700\nrepeat_interval = 60\n")


def typed(d):
    """What is typed to try the keyboard stays in the window and out of the file."""
    d.write("look = dark\n")
    d.use(DOWN + SAVE + "empty\n" + IN * 3 + "type abc\npause 300\n" + SAVE + "typed\n")
    is_((d.text(), d.rows("empty") != d.rows("typed")), ("look = dark\n", True))


def opened(d):
    """What was edited since the desktop started holds as soon as Settings is opened, and not before."""
    d.write("look = dark\n")
    script = (f"printf 'look = light\\n' > '{d.file}'; '{d.steady}' told '{d.dir}/first'; TIMBER_ICONS='{d.icons}' '{d.program}' & "
              f"until [ -e '{d.dir}/shown' ]; do sleep 0.05; done; '{d.steady}' told '{d.dir}/then'; wait")
    d.play(OPEN + SAVE + "shown\nclose\nwait exit 0\n", program=script)
    is_([(d.dir / x).read_text().split()[0] for x in ("first", "then")], ["1", "0"])


def again(d):
    """Read Again on the third page. Nothing that is edited holds before."""
    d.write("look = dark\n")
    p = d.start(OPEN + DOWN + DOWN + SAVE + "before\npause 2500\n" + SAVE + "still\n" + IN + "type \\n\npause 800\n" + SAVE + "after\nclose\nwait exit 0\n")
    end = time.monotonic() + 30
    while not (d.dir / "before").exists() and p.poll() is None and time.monotonic() < end:
        time.sleep(0.02)
    d.write("look = light\nlok = 1\n")
    d.end(p)
    is_([d.light(x) for x in ("before", "still", "after")], [False, False, True])


def wrong_lines(d):
    """A line that is not used is shown, and is gone once it is mended."""
    d.write("look = dark\n")
    d.use(DOWN + DOWN + SAVE + "good\n")
    d.write("look = dark\nlok = 1\n")
    d.use(DOWN + DOWN + SAVE + "bad\n")
    d.write("look = dark\n")
    d.use(DOWN + DOWN + SAVE + "mended\n")
    is_((d.rows("good") != d.rows("bad"), d.rows("good") == d.rows("mended")), (True, True))


def odd(d):
    """A value that is no option selects none, and survives a change of something else."""
    d.write("repeat_delay = 400\n")
    d.use(DOWN + SAVE + "usual\n")
    d.write("repeat_delay = 330\n")
    d.use(DOWN + SAVE + "odd\n" + UP + IN + LEFT)
    is_((d.text(), d.rows("usual") != d.rows("odd")), ("repeat_delay = 330\nlook = light\n", True))


def decided(d):
    """An option at the desktop's start goes before the file: the choice cannot be used, by keys or by hand, and nothing is written."""
    d.write("scale = 1\n")
    d.use(SAVE + "seen\n" + IN + LEFT + RIGHT + "screen 540 235\npress left\nrelease left\npause 300\n" + SAVE + "then\n", "--look", "light")
    is_((d.text(), d.light("seen"), d.light("then")), ("scale = 1\n", True, True))


def refused(d):
    """A file that may not be changed: it is said, the control stays, and the file too."""
    d.write("look = dark\n", 0o444)
    d.use(SAVE + "before\n" + IN + SAVE + "here\n" + LEFT + "pause 300\n" + SAVE + "after\n")
    is_((d.text(), d.light("after"), d.rows("here") != d.rows("after")), ("look = dark\n", False, True))


def elsewhere(d):
    """A change made in one window is seen in the other, which did not ask."""
    d.write("look = dark\n")
    script = f"TIMBER_ICONS='{d.icons}'; export TIMBER_ICONS; '{d.program}' & '{d.program}' & wait"
    d.play("wait windows 2\npause 800\n" + DOWN + SAVE + "before\n" + UP + IN + LEFT + "pause 600\n" + SAVE + "after\nclose\npause 300\nclose\nwait exit 0\n",
           program=script)
    is_((d.text(), d.light("after")), ("look = light\n", True))


def path_said(d):
    """The file is the one that the desktop names, whatever the environment says."""
    d.write("look = dark\n")
    other = d.dir / "other"
    d.play(OPEN + IN + LEFT + "close\nwait exit 0\n", program=f"XDG_CONFIG_HOME='{other}' HOME='{other}' TIMBER_ICONS='{d.icons}' exec '{d.program}'")
    is_((d.text(), other.exists()), ("look = light\n", False))


def no_group(d):
    """A desktop that has no such group: one sentence, no file, and nothing that could be pressed changes that."""
    steps = d.dir / "steps"
    steps.write_text("limit 20000\n" + OPEN + IN + LEFT + f"save {d.dir}/none\nclose\nwait exit 0\n")
    got = subprocess.run([d.server, "--scenario", steps, d.dir / "plain", "--", d.program], env={"PATH": "/usr/bin:/bin", "HOME": str(d.home),
                         "TIMBER_ICONS": str(d.icons)}, cwd="/", stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
    is_((got.returncode, list(d.home.iterdir())), (0, []))
    # Below the choice, where nothing stands otherwise.
    is_(len({c for row in d.rows("none")[256:300] for c in row[520:900]}) > 1, True)


def server_gone(d):
    """The desktop goes, and Settings ends with a word and a status instead of going round for ever."""
    p = d.start(OPEN + "wait windows 2\n", program=f"TIMBER_ICONS='{d.icons}' '{d.program}' 2>'{d.dir}/said'; echo $? > '{d.dir}/status'")
    end = time.monotonic() + 30
    while not d.socket.exists() and time.monotonic() < end:
        time.sleep(0.02)
    time.sleep(3)
    p.send_signal(signal.SIGKILL)
    p.communicate(timeout=20)
    end = time.monotonic() + 10
    while not (d.dir / "status").exists() and time.monotonic() < end:
        time.sleep(0.05)
    is_(((d.dir / "status").read_text().strip(), "\nsettings: " in "\n" + d.said()), ("1", True))


def words(d):
    """What is not for a window."""
    def run(*args):
        got = subprocess.run([d.program, *args], env={"PATH": "/usr/bin:/bin", "HORIZON_SOCKET": str(d.dir / "nobody")}, capture_output=True, text=True, timeout=20)
        return got.returncode, got.stdout, got.stderr
    is_(run("--version"), (0, "settings 0.0.0\n", ""))
    is_(run("--help")[::2], (0, ""))
    is_(run("--frobnicate")[0], 2)
    is_(run()[:2], (1, ""))


def silent_disk(d):
    """A limit: while the disk does not answer the window stands still, and then the change is saved and shown."""
    d.write("look = dark\n")
    faults = f"LD_PRELOAD='{d.library}' DYLD_INSERT_LIBRARIES='{d.library}' SETTINGS_FAULT='fsync 1 slow 2500'"
    d.play(OPEN + IN + LEFT + SAVE + "during\npause 3500\n" + SAVE + "after\nclose\nwait exit 0\n",
           program=f"{faults} TIMBER_ICONS='{d.icons}' exec '{d.program}'")
    is_((d.text(), d.light("during"), d.light("after")), ("look = light\n", False, True))


def pictures(d):
    """Both pages in light and dark, at one and two pixels a point, are the pictures in goldens/, which tools/draw-goldens makes. They
    have the letters that are in the program: with the desktop's font installed there are others, and then there is nothing to compare."""
    if Path("/usr/share/fonts/inter/Inter-Regular.ttf").exists():
        raise Wrong("the desktop's font is installed here, and the pictures are without it")
    off = []
    for look in ("light", "dark"):
        for scale in (1, 2):
            for page, (screen, corner) in d.shots(look, scale).items():
                name, got = f"{page}-{look}-{scale}", cut(screen, corner, scale)
                want = [[c for run in line.split() for c in ([run.split("*")[1]] * int(run.split("*")[0]) if "*" in run else [run])]
                        for line in (GOLDENS / f"{name}.px").read_text().splitlines()[1:]]
                edge = ROUND * scale
                for rows in (got, want):
                    for row in rows[-edge:]:
                        row[:edge] = row[-edge:] = [""] * edge
                if got != want:
                    off.append(f"{name}: {sum(a != b for r, s in zip(got, want) for a, b in zip(r, s))} pixels")
    is_(off, [])


def idle(d):
    """Six seconds of nothing, and no thread of it runs: so it draws nothing, and looks at no file."""
    d.write("look = dark\n")
    p = d.start(OPEN + "pause 14000\nclose\nwait exit 0\n", program=f"echo $$ > '{d.dir}/pid'; TIMBER_ICONS='{d.icons}' exec '{d.program}'")
    time.sleep(6)
    pid = int((d.dir / "pid").read_text())
    first = d.switches(pid)
    time.sleep(6)
    second = d.switches(pid)
    d.end(p)
    is_((first > 0, second - first), (True, 0))


ROWS = [("window.look", look), ("window.new.file", new_file), ("window.repeat", repeat), ("window.try", typed), ("window.reads.when.opened", opened),
        ("window.read.again", again), ("window.wrong.lines", wrong_lines), ("window.odd.value", odd), ("window.decided", decided),
        ("window.refused", refused), ("window.elsewhere", elsewhere), ("window.path.said", path_said), ("window.no.group", no_group),
        ("window.server.gone", server_gone), ("program.words", words), ("window.idle", idle),
        ("limit.silent-disk.window", silent_disk), ("window.pictures", pictures)]
