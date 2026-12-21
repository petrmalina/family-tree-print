"""External programs (Chrome or Chromium, Ghostscript, poppler) and safe file writing, shared by the scripts."""
import base64, os, pathlib, re, shutil, subprocess, sys, tempfile

BROWSERS = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "microsoft-edge",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
            os.path.expanduser("~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            os.path.expanduser("~/Applications/Chromium.app/Contents/MacOS/Chromium"))
TIMEOUT = int(os.environ.get("FTP_TIMEOUT", "900")) if os.environ.get("FTP_TIMEOUT", "900").isdigit() else sys.exit("FTP_TIMEOUT must be a number of seconds.")


def find_browser():
    """path of Chrome or Chromium, or None; FTP_BROWSER overrides the search"""
    own = os.environ.get("FTP_BROWSER")
    if own:
        return shutil.which(own)
    return next((shutil.which(p) for p in BROWSERS if shutil.which(p)), None)


def browser():
    return find_browser() or sys.exit("Google Chrome or Chromium not found (needed to print the page to PDF). "
                                      "Install one, or set FTP_BROWSER to its path.")


SANDBOX_HINT = ("If this runs inside a restricted command sandbox (for example the one of a coding agent), the browser "
                "cannot start there: run the command again outside the sandbox, with the user's approval.")


def browser_problem():
    """None when the browser can load a page here, otherwise the reason (found but blocked, for example by a sandbox)"""
    try:
        r = subprocess.run(headless("--dump-dom", "about:blank"), capture_output=True, text=True, errors="replace", timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return f"no answer in {TIMEOUT} s"
    except OSError as e:
        return e.strerror or str(e)
    if r.returncode == 0 and "<html" in r.stdout: return None
    if r.returncode == 0: return "it printed no page"
    last = ((r.stderr or "").strip().splitlines() or [""])[-1]
    return re.sub(r"^\[[^\]]*\]\s*", "", last) or f"exit code {r.returncode}"       # without Chrome's log prefix


def run(cmd, what, **kw):
    """runs a program; on failure stops with its own error output instead of a traceback"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=kw.pop("timeout", TIMEOUT), **kw)
    except FileNotFoundError:
        sys.exit(f"{what}: program {cmd[0]} not found.")
    except subprocess.TimeoutExpired:
        sys.exit(f"{what}: {os.path.basename(cmd[0])} did not finish in {TIMEOUT} s (FTP_TIMEOUT changes the limit).")
    if r.returncode:
        err = (r.stderr or r.stdout or "").strip().splitlines()[-15:]
        sys.exit(f"{what} failed ({os.path.basename(cmd[0])}, exit code {r.returncode}):\n  " + "\n  ".join(err))
    return r


def headless(*args):
    """command line for headless Chrome"""
    extra = ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []      # Chrome refuses to run as root otherwise
    return [browser(), "--headless=new", "--disable-gpu", *extra, *args]


def print_pdf(html_file, pdf_file, what="Printing to PDF"):
    """prints a local HTML page to PDF; the PDF appears only when it is complete"""
    tmp = _tmp_next_to(pdf_file, ".pdf")
    try:
        run(headless("--no-pdf-header-footer", f"--print-to-pdf={tmp}",
                     pathlib.Path(html_file).resolve().as_uri()), what)
        if not os.path.exists(tmp) or os.path.getsize(tmp) < 1000:
            sys.exit(f"{what} failed: the browser wrote no PDF. With Chromium from snap, keep the files in an ordinary "
                     "folder in your home directory (not in /tmp or a hidden folder). " + SANDBOX_HINT)
        os.replace(tmp, pdf_file)
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def outline_pdf(src, dst):
    """PDF with text converted to outlines (Ghostscript), for the print shop"""
    tmp = _tmp_next_to(dst, ".pdf")
    try:
        run(["gs", "-q", "-dBATCH", "-dNOPAUSE", "-dSAFER", "-sDEVICE=pdfwrite", "-dCompatibilityLevel=1.6", "-dNoOutputFonts",
             "-dAutoRotatePages=/None", "-sOutputFile=" + tmp.replace("%", "%%"), src], "Converting text to outlines")
        os.replace(tmp, dst)
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def write_text(path, text):
    """writes a text file in one step, so a failure never leaves half a file"""
    _write(path, text.encode("utf-8"))


def write_bytes(path, data):
    _write(path, data)


def _write(path, data):
    tmp = _tmp_next_to(path, ".tmp")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.remove(tmp)


def font_faces(font_file):
    """@font-face rules with the bundled fonts embedded, so nothing has to be installed"""
    def face(style, family, weight, slant):
        with open(font_file(style), "rb") as f:
            data = base64.b64encode(f.read()).decode()
        return f"@font-face {{ font-family:'{family}'; font-weight:{weight}; font-style:{slant}; src:url(data:font/otf;base64,{data}) }}"
    return [face("r", "Tree", 400, "normal"), face("i", "Tree", 400, "italic"), face("z", "Tree", 600, "normal"),
            face("zi", "Tree", 600, "italic"), face("title", "TreeTitle", 400, "normal")]


def _tmp_next_to(path, suffix):
    try:
        fd, tmp = tempfile.mkstemp(prefix="_tmp_", suffix=suffix, dir=os.path.dirname(os.path.abspath(path)))
    except OSError as e:
        sys.exit(f"Cannot write into {os.path.dirname(os.path.abspath(path))}: {e.strerror}. If a command sandbox limits where "
                 "files may be written, keep the definition file inside the allowed folder.")
    os.close(fd)
    mask = os.umask(0); os.umask(mask)
    os.chmod(tmp, 0o666 & ~mask)                     # the usual permissions of a new file, not the private ones of mkstemp
    return tmp
