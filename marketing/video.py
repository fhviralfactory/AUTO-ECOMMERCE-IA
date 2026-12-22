import shutil
import subprocess
import tempfile
from pathlib import Path


def render_authorized_slideshow(image_paths, output_path, *, rights_confirmed=False, seconds_per_image=3):
    if not rights_confirmed:
        raise ValueError("Confirmez que tous les médias sont autorisés avant le rendu")
    if not image_paths:
        raise ValueError("Fournissez au moins une image autorisée")
    if seconds_per_image <= 0 or seconds_per_image > 30:
        raise ValueError("seconds_per_image doit être compris entre 1 et 30")
    executable = shutil.which("ffmpeg")
    if not executable:
        raise RuntimeError("ffmpeg n'est pas installé; aucun téléchargement automatique n'est effectué")

    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="tech-smart-video-") as workdir:
        work = Path(workdir)
        entries = []
        for index, image_path in enumerate(image_paths):
            image = Path(image_path).resolve()
            if not image.is_file():
                raise ValueError(f"Média introuvable: {image}")
            suffix = image.suffix.lower()
            if suffix not in (".png", ".jpg", ".jpeg", ".webp"):
                raise ValueError(f"Format image non pris en charge: {suffix}")
            safe_name = f"slide-{index:04d}{suffix}"
            shutil.copyfile(image, work / safe_name)
            entries.append(f"file '{safe_name}'\nduration {seconds_per_image}\n")
        entries.append(f"file 'slide-{len(entries) - 1:04d}{Path(image_paths[-1]).suffix.lower()}'\n")
        manifest = work / "slides.txt"
        manifest.write_text("".join(entries), encoding="utf-8")
        subprocess.run(
            [
                executable, "-hide_banner", "-loglevel", "error", "-f", "concat",
                "-safe", "0", "-i", str(manifest), "-vsync", "vfr",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
            ],
            cwd=work,
            check=True,
            timeout=300,
        )
    return output
