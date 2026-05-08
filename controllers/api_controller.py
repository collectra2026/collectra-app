"""
COLLECTRA — API Controller
- /api/audio/<cle>  : retourne un MP3 pré-enregistré (la voix de l'utilisatrice)
- /api/speech       : reconnaissance vocale (Google) — INCHANGÉE

⚠ Plus aucun TTS / IA / edge-tts. UNIQUEMENT la voix réelle.
"""
from flask import Blueprint, jsonify, request
import os, base64, tempfile, subprocess, re

api_bp = Blueprint('api', __name__)

AUDIO_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'static', 'audio')


# ─────────────────────────────────────────────
# 1) Audio pré-enregistré (la voix de l'utilisatrice)
# ─────────────────────────────────────────────
@api_bp.route('/api/audio/<cle>')
def get_audio(cle):
    """Retourne le fichier audio en base64."""
    # Sécurité : on n'autorise que des clés simples (alphanumérique + _ -)
    if not re.match(r'^[\w\-]+$', cle):
        return jsonify({"ok": False, "erreur": "cle invalide"}), 400

    for ext in ('.mp3', '.wav', '.ogg'):
        path = os.path.join(AUDIO_DIR, cle + ext)
        if os.path.exists(path):
            with open(path, 'rb') as f:
                data = base64.b64encode(f.read()).decode()
            mime = (
                'audio/mpeg' if ext == '.mp3'
                else 'audio/wav' if ext == '.wav'
                else 'audio/ogg'
            )
            return jsonify({"ok": True, "data": data, "mime": mime})
    return jsonify({"ok": False, "erreur": f"audio '{cle}' introuvable"})


# ─────────────────────────────────────────────
# 2) Reconnaissance vocale (Google Speech) — INCHANGÉE
# ─────────────────────────────────────────────
@api_bp.route('/api/speech', methods=['POST'])
def speech_recognition():
    try:
        import speech_recognition as sr

        if 'audio' not in request.files:
            return jsonify({"ok": False, "erreur": "pas de fichier audio"}), 400

        f = request.files['audio']

        with tempfile.NamedTemporaryFile(suffix='.webm', delete=False) as src_file:
            f.save(src_file.name)
            src_path = src_file.name

        wav_path = src_path.replace('.webm', '.wav')

        try:
            subprocess.run(
                ['ffmpeg', '-y', '-i', src_path,
                 '-ac', '1', '-ar', '16000', '-sample_fmt', 's16', wav_path],
                check=True, capture_output=True, timeout=15
            )
        except FileNotFoundError:
            try: os.unlink(src_path)
            except: pass
            return jsonify({"ok": False, "erreur": "ffmpeg non installé sur le serveur"}), 500
        except subprocess.CalledProcessError:
            try: os.unlink(src_path)
            except: pass
            return jsonify({"ok": False, "erreur": "conversion audio échouée"}), 500

        r = sr.Recognizer()
        texte_reconnu = ""
        for lang in ["ar-MA", "ar", "fr-FR"]:
            try:
                with sr.AudioFile(wav_path) as source:
                    audio = r.record(source)
                texte_reconnu = r.recognize_google(audio, language=lang)
                if texte_reconnu:
                    break
            except sr.UnknownValueError:
                continue
            except Exception:
                continue

        try: os.unlink(src_path)
        except: pass
        try: os.unlink(wav_path)
        except: pass

        if not texte_reconnu:
            return jsonify({"ok": False, "texte": "", "nombre": None})

        ar_map = {
            "صفر": "0", "واحد": "1", "وحدة": "1", "اثنان": "2", "اثنين": "2", "جوج": "2",
            "ثلاثة": "3", "تلاتة": "3", "ثلاث": "3",
            "أربعة": "4", "ربعة": "4", "أربع": "4",
            "خمسة": "5", "خمس": "5",
            "ستة": "6", "ست": "6",
            "سبعة": "7", "سبع": "7",
            "ثمانية": "8", "تمنية": "8", "ثمان": "8",
            "تسعة": "9", "تسع": "9",
            "عشرة": "10", "عشر": "10",
            "عشرين": "20", "ثلاثين": "30", "أربعين": "40", "خمسين": "50",
            "ستين": "60", "سبعين": "70", "ثمانين": "80", "تسعين": "90",
            "مية": "100", "مائة": "100", "ميتين": "200",
            "ألف": "1000", "الف": "1000",
        }
        for mot, val in ar_map.items():
            if mot in texte_reconnu:
                return jsonify({"ok": True, "texte": texte_reconnu, "nombre": val})

        ar_digits = "٠١٢٣٤٥٦٧٨٩"
        latin_digits = "0123456789"
        trad = str.maketrans(ar_digits, latin_digits)
        texte_norm = texte_reconnu.translate(trad)
        nums = re.findall(r'\d+', texte_norm)
        if nums:
            nombre = max(nums, key=len)
            return jsonify({"ok": True, "texte": texte_reconnu, "nombre": nombre})

        return jsonify({"ok": False, "texte": texte_reconnu, "nombre": None})

    except Exception as e:
        return jsonify({"ok": False, "erreur": str(e)}), 500
