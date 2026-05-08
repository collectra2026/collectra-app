/**
 * COLLECTRA — Gestionnaire Audio (UNIQUEMENT la voix de l'utilisatrice)
 *
 *  Règle absolue : UN SEUL audio peut jouer à la fois.
 *  - Quand on lance un nouvel audio, l'ancien est coupé instantanément.
 *  - Tout setTimeout en attente est annulé pour empêcher les fusions.
 *
 *  Fonctions :
 *    playAudio(cle)            — joue le MP3 (coupe l'ancien)
 *    playAudioAndWait(cle)     — joue et attend la fin (Promise)
 *    playAudioChain(...cles)   — enchaîne plusieurs audios sans fusion
 *    playAudioThenGo(cle, url) — joue puis navigue (utilisé pour bonjour_xxx)
 *    stopAudio()               — coupe immédiatement
 */

let currentAudio = null;
let pendingTimeouts = [];   // tous les setTimeout en attente d'audio

function _clearPending() {
    pendingTimeouts.forEach(id => clearTimeout(id));
    pendingTimeouts = [];
}

function stopAudio() {
    _clearPending();
    if (currentAudio) {
        try {
            currentAudio.pause();
            currentAudio.currentTime = 0;
            currentAudio.onended = null;
            currentAudio.onerror = null;
            currentAudio.src = '';
        } catch (e) {}
        currentAudio = null;
    }
}

// Helper : récupère le blob URL d'un audio à partir de la clé
async function _getAudioBlobUrl(cle) {
    const resp = await fetch(`/api/audio/${cle}`);
    const data = await resp.json();
    if (!data.ok) return null;
    const blob = await fetch(`data:${data.mime};base64,${data.data}`).then(r => r.blob());
    return URL.createObjectURL(blob);
}

// ─────────────────────────────────────────────
// playAudio : joue un MP3, coupe l'ancien
// ─────────────────────────────────────────────
async function playAudio(cle) {
    if (!cle) return;
    stopAudio();   // ← coupe TOUT (audio en cours + setTimeouts)
    try {
        const url = await _getAudioBlobUrl(cle);
        if (!url) {
            console.warn('[Audio] Fichier introuvable :', cle);
            return;
        }
        const audio = new Audio(url);
        currentAudio = audio;
        audio.onended = () => {
            URL.revokeObjectURL(url);
            if (currentAudio === audio) currentAudio = null;
        };
        audio.onerror = () => {
            URL.revokeObjectURL(url);
            if (currentAudio === audio) currentAudio = null;
        };
        await audio.play().catch(() => {});
    } catch (e) {
        console.log('[Audio]', e);
    }
}

// ─────────────────────────────────────────────
// playAudioAndWait : joue et résout à la fin
// ─────────────────────────────────────────────
function playAudioAndWait(cle) {
    return new Promise(async (resolve) => {
        if (!cle) { resolve(); return; }
        stopAudio();
        try {
            const url = await _getAudioBlobUrl(cle);
            if (!url) { resolve(); return; }
            const audio = new Audio(url);
            currentAudio = audio;
            audio.onended = () => {
                URL.revokeObjectURL(url);
                if (currentAudio === audio) currentAudio = null;
                resolve();
            };
            audio.onerror = () => {
                URL.revokeObjectURL(url);
                if (currentAudio === audio) currentAudio = null;
                resolve();
            };
            audio.play().catch(() => resolve());
        } catch (e) { resolve(); }
    });
}

// ─────────────────────────────────────────────
// playAudioChain : enchaîne plusieurs audios SANS fusion
// Ex : playAudioChain('accueil', 'qui_es_tu')
//     → joue 'accueil', attend la fin, joue 'qui_es_tu'
// ─────────────────────────────────────────────
async function playAudioChain(...cles) {
    for (const cle of cles) {
        await playAudioAndWait(cle);
        // Si entre-temps un autre audio a été lancé (ex: clic utilisateur)
        // currentAudio pointera ailleurs → on s'arrête
        if (currentAudio !== null) return;
    }
}

// ─────────────────────────────────────────────
// playAudioThenGo : joue le MP3 puis navigue/soumet
// Indispensable pour les boutons type "bonjour_<prenom>"
// car le submit/navigation tue l'audio sinon.
// ─────────────────────────────────────────────
async function playAudioThenGo(cle, action) {
    // Joue l'audio jusqu'à la fin avant d'exécuter l'action de navigation
    await playAudioAndWait(cle);
    if (typeof action === 'function') {
        action();
    } else if (typeof action === 'string') {
        window.location.href = action;
    }
}

// Quand on quitte la page, on coupe net
window.addEventListener('beforeunload', stopAudio);
window.addEventListener('pagehide', stopAudio);

// ─────────────────────────────────────────────
// Enregistrement vocal (INCHANGÉ)
// ─────────────────────────────────────────────
let mediaRecorder = null;
let audioChunks = [];

async function recordVoice(durationMs = 5000) {
    return new Promise(async (resolve, reject) => {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            audioChunks = [];
            let mimeType = 'audio/webm;codecs=opus';
            if (!MediaRecorder.isTypeSupported(mimeType)) {
                mimeType = 'audio/webm';
                if (!MediaRecorder.isTypeSupported(mimeType)) mimeType = '';
            }
            mediaRecorder = mimeType
                ? new MediaRecorder(stream, { mimeType })
                : new MediaRecorder(stream);

            mediaRecorder.ondataavailable = (e) => {
                if (e.data.size > 0) audioChunks.push(e.data);
            };
            mediaRecorder.onstop = () => {
                stream.getTracks().forEach(t => t.stop());
                const blob = new Blob(audioChunks, {
                    type: mediaRecorder.mimeType || 'audio/webm'
                });
                resolve(blob);
            };
            mediaRecorder.onerror = (e) => reject(e.error || e);

            mediaRecorder.start();
            setTimeout(() => {
                if (mediaRecorder && mediaRecorder.state !== 'inactive') {
                    mediaRecorder.stop();
                }
            }, durationMs);
        } catch (err) {
            reject(err);
        }
    });
}
