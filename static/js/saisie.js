/**
 * COLLECTRA — Application Saisie Web (UNIQUEMENT la voix de l'utilisatrice)
 *
 *  - Plus aucun appel à speakAI / edge-tts.
 *  - Uniquement playAudio(cle) avec les MP3 pré-enregistrés.
 *  - Quand une nouvelle voix doit jouer, l'ancienne est coupée (stopAudio).
 *
 *  ⚠ NOUVEAU : modal d'alerte d'anomalie
 *  Si la femme entre une valeur ≠ recette :
 *    - Une fenêtre rouge apparaît avec la valeur entrée vs la valeur attendue
 *    - Audio "valeur_invalide" joué automatiquement
 *    - 2 boutons : "Corriger" (efface et redémarre) ou "Confirmer quand même" (enregistre comme anomalie)
 */
const SaisieApp = (() => {
    let questions = [], element = {}, palier = '';
    let qIdx = 0, valeur = '', ecoute = false, tentatives = 0;

    function audioPourQuestion(q) {
        return q && q.cle_audio ? q.cle_audio : 'dis_chiffre';
    }

    // ─────────────────────────────────────────────
    // NOUVEAU : enchaîne les audios pour une question
    // Pour les ingrédients d'un produit :
    //   1) on joue d'abord le nom de la plante (plante_P001)
    //   2) puis la question générique (question_ingredient)
    // Pour les autres questions, on joue juste cle_audio.
    // ─────────────────────────────────────────────
    async function jouerAudioQuestion(q) {
        if (!q) return;
        // Si c'est une question d'ingrédient (avec element_override),
        // on joue d'abord le nom de la plante puis la question
        if (q.element_override && q.element_override.code) {
            const cleNomPlante = 'plante_' + q.element_override.code;
            await playAudioAndWait(cleNomPlante);
        }
        // Puis on joue la question elle-même
        await playAudioAndWait(audioPourQuestion(q));
    }

    async function init(qs, elem, pal) {
        questions = qs; element = elem; palier = pal;
        render();
        // Ne pas rejouer le nom de l'élément ici — il a déjà été joué
        // dans la page de sélection (playAudioThenGo) quand la femme a cliqué.
        if (qs[0]) {
            // Pour les produits : on joue le nom de la plante (ingrédient) + la question
            // Pour les plantes : on joue juste la question
            await jouerAudioQuestion(qs[0]);
        }
    }

    function getPhotoSrc(elem, isPlante) {
        if (isPlante) return `/static/plantes/${elem.code}.jpg`;
        return `/static/produits/${elem.code}.png`;
    }

    function render() {
        const app = document.getElementById('saisie-app');
        if (qIdx >= questions.length) { window.location.href = '/fin_session'; return; }
        const q = questions[qIdx];
        const elemAff = q.element_override || element;
        const isPlante = !!q.element_override || palier === 'plantes';
        const photoSrc = getPhotoSrc(elemAff, isPlante);
        const altSrc = isPlante
            ? `/static/plantes/${elemAff.code}.jpeg`
            : `/static/produits/${elemAff.code}.jpg`;
        const unite = q.unite || 'g';
        const pct = Math.round(((qIdx) / questions.length) * 100);

        app.innerHTML = `
        <div class="saisie-v2">

          <div class="progress-bar-wrap">
            <div class="progress-bar-fill" style="width:${pct}%"></div>
            <div class="progress-bar-label">السؤال ${qIdx+1}</div>
            <div class="progress-bar-count">${qIdx+1} / ${questions.length}</div>
          </div>

          <div class="question-banner">
            <div class="qb-top">
              <span class="qb-counter">السؤال ${qIdx+1} من ${questions.length}</span>
              <span class="qb-status">🔵 مستعدة</span>
            </div>
            <div class="qb-text">${q.darija}</div>
            <button class="qb-replay" onclick="SaisieApp.rejouer()">🔊 سمعي السؤال</button>
          </div>

          <div class="saisie-v2-body">

            <div class="clavier-v2">
              ${['9','8','7','6','5','4','3','2','1'].map(n=>
                `<button class="key-v2" onclick="SaisieApp.touche('${n}')">${n}</button>`
              ).join('')}
              <button class="key-v2 key-v2-ok" onclick="SaisieApp.confirmer()">
                <span class="ok-icon">✅</span><span>تأكيد</span>
              </button>
              <button class="key-v2" onclick="SaisieApp.touche('0')">0</button>
              <button class="key-v2 key-v2-del" onclick="SaisieApp.touche('⌫')">⌫</button>
            </div>

            <div class="ecran-v2">
              <div class="ecran-label">الجواب</div>
              <div class="ecran-box">
                <div class="ecran-val">
                  <span id="display-val" class="ecran-num">${valeur||'0'}</span>
                  <span class="ecran-unit">${unite}</span>
                </div>
                <div id="display-status" class="ecran-hint">دخلي الرقم أو جاوبي بصوتك</div>
              </div>
            </div>

            <div class="plante-card-v2">
              <img src="${photoSrc}"
                   onerror="this.src='${altSrc}';this.onerror=function(){this.style.display='none';document.getElementById('emoji-fb').style.display='block'}"
                   class="plante-photo-v2" alt="${elemAff.nom_ar}">
              <div id="emoji-fb" style="display:none;font-size:64px;text-align:center">${elemAff.emoji||'🌿'}</div>
              <div class="plante-nom-ar">${elemAff.nom_ar}</div>
              <div class="plante-nom-fr">${elemAff.nom_fr}</div>
              ${(palier === 'produits' && element && element.nom_ar) ?
                `<div class="plante-context">داخل ${element.nom_ar}</div>` : ''}
              ${q.qte_recette ?
                `<div class="recette-v2"><span class="recette-label">الوصفة</span><span class="recette-val">${q.qte_recette} g</span></div>` : ''}
            </div>
          </div>

          <div class="bottom-bar-v2">
            <button class="btn-v2 btn-v2-fin" onclick="SaisieApp.terminer()">خلصنا</button>
            <button class="btn-v2 btn-v2-passer" onclick="SaisieApp.passer()">📋 عنصر آخر</button>
            <button class="btn-v2 btn-v2-mic" id="btn-mic" onclick="SaisieApp.lancerMicro()">🎙 جاوبي بصوتك</button>
          </div>

        </div>

        <!-- ═══ Modal d'anomalie (cachée par défaut) ═══ -->
        <div id="modal-anomalie" class="modal-anomalie hidden">
          <div class="modal-anomalie-box">
            <div class="modal-anomalie-icon">⚠️</div>
            <h2 class="modal-anomalie-title">انتبهي! الرقم ما مطابقش</h2>
            <p class="modal-anomalie-sub">Attention ! La valeur ne correspond pas à la recette</p>

            <div class="modal-anomalie-compare">
              <div class="compare-item compare-attendu">
                <div class="compare-label">الوصفة كتقول</div>
                <div class="compare-val" id="modal-recette">— g</div>
              </div>
              <div class="compare-vs">≠</div>
              <div class="compare-item compare-saisi">
                <div class="compare-label">دخلتي</div>
                <div class="compare-val" id="modal-saisie">— g</div>
              </div>
            </div>

            <p class="modal-anomalie-question">واش متأكدة من الرقم؟</p>

            <div class="modal-anomalie-actions">
              <button class="btn-modal btn-modal-corriger" onclick="SaisieApp.modalCorriger()">
                ✏️ صححي الرقم
                <span class="btn-sub">Corriger</span>
              </button>
              <button class="btn-modal btn-modal-confirmer" onclick="SaisieApp.modalConfirmerQuandMeme()">
                ✓ متأكدة، سجّلي
                <span class="btn-sub">Confirmer quand même</span>
              </button>
            </div>
          </div>
        </div>`;
    }

    function setStatus(txt, color='#7A8BB0') {
        const el = document.getElementById('display-status');
        if (el) { el.textContent = txt; el.style.color = color; el.style.fontSize = '14px'; }
    }

    function setVal(v) {
        valeur = v;
        const el = document.getElementById('display-val');
        if (el) { el.textContent = v||'0'; el.style.color = '#27AE60'; }
    }

    function touche(t) {
        if (t==='⌫') { setVal(valeur.slice(0,-1)); }
        else if (valeur.length<6) { setVal(valeur+t); }
        setStatus('أدخلي الرقم بالكيبورد أو بصوتك 👇');
    }

    // ─────────────────────────────────────────────
    // CONFIRMER : on vérifie la valeur
    // Si différente de la recette → on ouvre la modal d'alerte
    // ─────────────────────────────────────────────
    async function confirmer() {
        if (!valeur) {
            setStatus('⚠ من فضلك أدخلي رقم', '#E74C3C');
            playAudio('valeur_vide');
            return;
        }
        const v = parseFloat(valeur);
        if (isNaN(v) || v < 0) {
            setStatus('⚠ الرقم ما صحش', '#E74C3C');
            playAudio('valeur_invalide');
            return;
        }
        const q = questions[qIdx];

        // Vérifier si la valeur diffère de la recette → ALERTE
        if (q.qte_recette && parseFloat(v) !== parseFloat(q.qte_recette)) {
            ouvrirModalAnomalie(v, q.qte_recette);
            return;
        }

        // Sinon → enregistrement normal sans anomalie
        await enregistrerEtAvancer(v, q, false);
    }

    // ─────────────────────────────────────────────
    // MODAL ANOMALIE
    // ─────────────────────────────────────────────
    function ouvrirModalAnomalie(valeurSaisie, valeurRecette) {
        const modal = document.getElementById('modal-anomalie');
        const recetteEl = document.getElementById('modal-recette');
        const saisieEl = document.getElementById('modal-saisie');
        if (recetteEl) recetteEl.textContent = `${valeurRecette} g`;
        if (saisieEl) saisieEl.textContent = `${valeurSaisie} g`;
        if (modal) modal.classList.remove('hidden');
        // Audio d'alerte
        playAudio('valeur_invalide');
    }

    function fermerModal() {
        const modal = document.getElementById('modal-anomalie');
        if (modal) modal.classList.add('hidden');
    }

    // Bouton "Corriger" → on ferme la modal et on efface
    function modalCorriger() {
        fermerModal();
        setVal('');
        setStatus('✏️ صححي الرقم', '#F39C12');
        // Rejouer la question pour aider la femme
        const q = questions[qIdx];
        if (q) setTimeout(() => playAudio(audioPourQuestion(q)), 400);
    }

    // Bouton "Confirmer quand même" → on enregistre comme anomalie
    async function modalConfirmerQuandMeme() {
        fermerModal();
        const q = questions[qIdx];
        const v = parseFloat(valeur);
        await enregistrerEtAvancer(v, q, true);
    }

    // ─────────────────────────────────────────────
    // ENREGISTREMENT ET PASSAGE À LA QUESTION SUIVANTE
    // ─────────────────────────────────────────────
    async function enregistrerEtAvancer(v, q, anomalie) {
        await sauvegarder(v, q, anomalie);
        // Audio différent selon anomalie ou pas
        if (anomalie) {
            // On a quand même enregistré — on signale et on passe
            setStatus('⚠️ تم تسجيل الرقم مع ملاحظة', '#E67E22');
        } else {
            playAudio('saisie_ok');
            setStatus('✅ تم التسجيل', '#27AE60');
        }
        valeur = ''; tentatives = 0;
        qIdx++;
        setTimeout(() => {
            render();
            if (qIdx < questions.length) {
                // ⚡ Au lieu de juste cle_audio, on enchaîne nom-plante + question
                setTimeout(() => jouerAudioQuestion(questions[qIdx]), 1500);
            }
        }, 1500);
    }

    async function sauvegarder(v, q, anomalie) {
        const elemAff = q.element_override || element;
        await fetch('/api/sauvegarder', {
            method:'POST',
            headers:{'Content-Type':'application/json'},
            body: JSON.stringify({
                palier, anomalie,
                element_code: elemAff.code,
                element_nom_ar: elemAff.nom_ar,
                element_nom_fr: elemAff.nom_fr,
                question_id: q.id,
                question_fr: q.question_fr,
                valeur: String(v),
                unite: q.unite||'g',
                qte_recette: q.qte_recette,
                mode: 'manuel'
            })
        });
    }

    // ─────────────────────────────────────────────
    // MICRO
    // ─────────────────────────────────────────────
    async function lancerMicro() {
        if (ecoute) return;
        ecoute = true;
        stopAudio();
        await playAudioAndWait('dis_chiffre');
        const btn = document.getElementById('btn-mic');
        if (btn) { btn.textContent = '⏺ كنسمع...'; btn.style.background = '#27AE60'; }
        setStatus('🎙 قولي الرقم بصوت واضح... (5 ثواني)', '#27AE60');
        try {
            const audioBlob = await recordVoice(5000);
            const formData = new FormData();
            formData.append('audio', audioBlob, 'voix.webm');
            const resp = await fetch('/api/speech', { method: 'POST', body: formData });
            const data = await resp.json();

            ecoute = false;
            if (btn) { btn.textContent = '🎙 جاوبي بصوتك'; btn.style.background = '#F39C12'; }

            if (data.ok && data.nombre) {
                setVal(data.nombre);
                setStatus(`✅ سمعت: ${data.nombre} — واكدي أو صححي`, '#27AE60');
                tentatives = 0;
            } else {
                tentatives++;
                if (tentatives>=2) {
                    setStatus('❌ ما فهمتكش. استخدمي الأرقام 👆', '#E74C3C');
                    playAudio('repete');
                } else {
                    setStatus('⚠ ما سمعتكش. عاودي مرة أخرى 🎙', '#F39C12');
                    playAudio('repete');
                }
            }
        } catch(e) {
            ecoute = false;
            if (btn) { btn.textContent = '🎙 جاوبي بصوتك'; btn.style.background = '#F39C12'; }
            if (e && (e.name === 'NotAllowedError' || e.name === 'PermissionDeniedError')) {
                setStatus('🚫 السماح بالميكروفون مرفوض. فعّليه في المتصفح', '#E74C3C');
            } else {
                setStatus('❌ خطأ في الميكروفون. استخدمي الأرقام', '#E74C3C');
            }
            console.error('[Micro]', e);
        }
    }

    function rejouer() {
        const q = questions[qIdx];
        if (q) jouerAudioQuestion(q);   // ⚡ joue plante_xxx + question
    }

    function passer() {
        stopAudio();
        playAudio('autre_element');
        setTimeout(() => { window.location.href = `/selection/${palier}`; }, 200);
    }

    function terminer() {
        stopAudio();
        window.location.href = '/fin_session';
    }

    return {
        init, touche, confirmer, lancerMicro, rejouer, passer, terminer,
        modalCorriger, modalConfirmerQuandMeme
    };
})();
