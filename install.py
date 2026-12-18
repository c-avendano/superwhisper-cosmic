import subprocess, re
import hashlib, json, os, pathlib, shutil, sys, tarfile, tempfile, urllib.request
P = pathlib.Path
root = P.home()/".local/opt/superwhisper"
def stage():
    if os.uname().machine != "x86_64":
        sys.exit("This guide targets x86_64 only.")
    choices = []
    for page in range(1, 6):
        url = f"https://api.github.com/repos/superultrainc/superwhisper-linux-releases/releases?per_page=100&page={page}"
        with urllib.request.urlopen(url,timeout=30) as response:
            releases = json.load(response)
        choices = [a for r in releases if not r["prerelease"] for a in r["assets"]
                   if "x86_64" in a["name"] and a["name"].endswith(".tar.zst") and re.search(r"(?<![0-9.])1[.]5[.]0(?![0-9])", a["name"]+" "+r["tag_name"])]
        if choices or len(releases)<100:
            break
    if len(choices)!=1 or not (choices[0].get("digest") or "").startswith("sha256:"):
        sys.exit("Couldn't identify one checksummed Linux build. Check the 1.5.0 release.")
    asset = choices[0]
    print("Downloading",asset["name"],flush=True)
    root.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root.parent) as tmp:
        file = P(tmp)/"download"
        with urllib.request.urlopen(asset["browser_download_url"],timeout=120) as src, file.open("wb") as dst:
            shutil.copyfileobj(src,dst)
        with file.open("rb") as src:
            if "sha256:"+hashlib.file_digest(src,"sha256").hexdigest()!=asset["digest"]:
                sys.exit("Checksum failed")
        app=P(tmp)/"app"
        app.mkdir()
        with tarfile.open(file) as archive:
            archive.extractall(app,filter="data")
        src=P(__file__).resolve().parent
        scripts=app/"superwhisper-omarchy-x86_64-1.5.0/app/scripts"
        portal=scripts/"desktop_portal.py"
        if hashlib.sha256(portal.read_bytes()).hexdigest()!="b60dd933f35d1a7ecc8128f6c7c80ff6b4903a033d09e314a100be73066d8d83":
            sys.exit("Unexpected desktop helper. No patch applied.")
        shutil.copy2(portal,app/"desktop_portal.original.py")
        code=portal.read_text()
        i=code.index("        keys = CHORDS.get(chord",code.index("    def paste(self, chord):"))
        patch="""        if cosmic():
            import subprocess
            helper = Path(__file__).with_name("cosmic_paste.py")
            try:
                result = subprocess.run([sys.executable, str(helper), chord],
                                        timeout=2, stderr=subprocess.PIPE)
                if result.returncode:
                    print("COSMIC paste:", result.stderr.decode(errors="replace"), file=sys.stderr)
                return result.returncode == 0
            except (OSError, subprocess.TimeoutExpired):
                return False
"""
        portal.write_text(code[:i]+patch+code[i:])
        shutil.copyfile(src/"cosmic_paste.py",scripts/"cosmic_paste.py")
        (app/"notification-filter").mkdir()
        shutil.copyfile(src/"notify-send",app/"notification-filter/notify-send")
        (app/"notification-filter/notify-send").chmod(0o700)
        (app/"app").symlink_to(scripts.parent.relative_to(app))
        for name in ("config","cache","data","state"):
            (app/"profile"/name).mkdir(parents=True)
        for command in ("superwhisper","superwhisper-uninstall"):
            shutil.copyfile(src/command,app/command)
            (app/command).chmod(0o700)
        shutil.copyfile(src/"superwhisper.service",app/"superwhisper.service")
        desktop = ("[Desktop Entry]\nType=Application\n" +
                   (app/"app/assets/desktop/launcher.ini").read_text() +
                   f'\nExec="{home}/.local/bin/superwhisper" settings --window\n'
                   f'Icon={root}/app/assets/app-icon/256.png\n'
                   'Terminal=false\nStartupWMClass=com.superwhisper.Superwhisper\n'
                   'Categories=Utility;Accessibility;\n')
        (app/"com.superwhisper.Superwhisper.desktop").write_text(desktop)
        app.chmod(0o700)
        app.rename(root)

home = P.home()
unit = home/".config/systemd/user/superwhisper.service"
desktop = home/".local/share/applications/com.superwhisper.Superwhisper.desktop"
commands = [home/".local/bin"/name for name in ("superwhisper", "superwhisper-uninstall")]

def install():
    if os.getuid()==0 or not re.fullmatch(r"/[a-zA-Z0-9_./-]+",str(home)):
        sys.exit("Run as a regular desktop user with a simple home directory path.")
    targets = [*commands,unit,desktop]
    for path in [root,*targets,unit.parent/"graphical-session.target.wants"/unit.name]:
        if os.path.lexists(path):
            sys.exit(f"Already present: {path}. Refusing to overwrite.")
    subprocess.run(["systemctl","--user","show-environment"],stdout=subprocess.DEVNULL,check=True)
    stage()
    installed=[]
    try:
        for path in targets:
            path.parent.mkdir(parents=True,exist_ok=True)
            with path.open("xb") as out:
                installed.append(path)
                out.write((root/path.name).read_bytes())
            path.chmod(0o755 if path in commands else 0o644)
    except Exception:
        for path in installed:
            path.unlink()
        shutil.rmtree(root)
        raise
    print("Installed. To remove, run",commands[1])
    subprocess.run(["systemctl","--user","daemon-reload"],check=True)
    subprocess.run(["systemctl","--user","enable","--now",unit.name],check=True)
    print("Open Superwhisper and add these two custom shortcuts in COSMIC Settings:")
    print("F9:",commands[0],"record")
    print("Shift+Escape:",commands[0],"cancel")

if __name__=="__main__":
    os.umask(0o077)
    install()
