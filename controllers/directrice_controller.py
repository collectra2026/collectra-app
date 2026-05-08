from flask import Blueprint, render_template, session, redirect, url_for, send_file
from models.data import dm, FEMMES, PRODUITS, RECETTES, PLANTES_IDX
import datetime, io, os

directrice_bp = Blueprint('directrice', __name__)

def dir_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get('role') != 'directrice':
            return redirect(url_for('auth.index'))
        return f(*args, **kwargs)
    return decorated

@directrice_bp.route('/dashboard')
@dir_required
def dashboard():
    saisies_jour = dm.get_saisies_du_jour()
    toutes = dm.get_toutes_saisies()
    connexions = dm.get_connexions()
    anomalies = dm.get_anomalies_jour()
    derniere = saisies_jour[-1] if saisies_jour else None

    # ════════════════════════════════════════════════
    # DONNÉES POUR LES GRAPHIQUES
    # ════════════════════════════════════════════════

    # 1) Évolution des saisies sur les 7 derniers jours
    aujourdhui = datetime.date.today()
    jours_labels = []
    jours_data = []
    jours_anom = []
    for i in range(6, -1, -1):
        jour = aujourdhui - datetime.timedelta(days=i)
        jour_str = jour.strftime("%Y-%m-%d")
        nb = sum(1 for s in toutes if s.get("date", "")[:10] == jour_str)
        nb_a = sum(1 for s in toutes if s.get("date", "")[:10] == jour_str and s.get("anomalie"))
        jours_labels.append(jour.strftime("%d/%m"))
        jours_data.append(nb)
        jours_anom.append(nb_a)

    # 2) Répartition plantes vs produits (donut)
    nb_plantes_total = sum(1 for s in toutes if s.get("palier") == "plantes")
    nb_produits_total = sum(1 for s in toutes if s.get("palier") == "produits")

    # 3) Top 5 femmes les plus actives (histogramme horizontal)
    saisies_par_femme = {}
    for s in toutes:
        nom = s.get("prenom_fr", "")
        ar = s.get("prenom_ar", "")
        if nom:
            if nom not in saisies_par_femme:
                saisies_par_femme[nom] = {"count": 0, "ar": ar}
            saisies_par_femme[nom]["count"] += 1
    top_femmes = sorted(saisies_par_femme.items(), key=lambda x: x[1]["count"], reverse=True)[:5]
    max_count = top_femmes[0][1]["count"] if top_femmes else 1

    # 4) Top 5 plantes les plus utilisées (barres verticales)
    plantes_count = {}
    for s in toutes:
        if s.get("palier") == "plantes":
            nom = s.get("element_nom_fr", "")
            if nom:
                plantes_count[nom] = plantes_count.get(nom, 0) + 1
    top_plantes = sorted(plantes_count.items(), key=lambda x: x[1], reverse=True)[:5]

    return render_template('dashboard.html',
        user=session['user'],
        nb_saisies=len(saisies_jour),
        nb_plantes=len([s for s in saisies_jour if s.get('palier')=='plantes']),
        nb_produits=len([s for s in saisies_jour if s.get('palier')=='produits']),
        nb_femmes=len(set(s['id_femme'] for s in saisies_jour)),
        nb_anomalies=len(anomalies),
        nb_connexions=len(connexions),
        nb_total=len(toutes),
        derniere=derniere,
        date=datetime.date.today().strftime("%d/%m/%Y"),
        # Données pour les graphiques
        jours_labels=jours_labels,
        jours_data=jours_data,
        jours_anom=jours_anom,
        nb_plantes_total=nb_plantes_total,
        nb_produits_total=nb_produits_total,
        top_femmes=[{"nom": k, "ar": v["ar"], "count": v["count"],
                     "pct": int(v["count"]*100/max_count) if max_count else 0}
                    for k, v in top_femmes],
        top_plantes_labels=[p[0] for p in top_plantes],
        top_plantes_data=[p[1] for p in top_plantes],
    )

@directrice_bp.route('/journal')
@dir_required
def journal():
    return render_template('journal.html',
        saisies=dm.get_toutes_saisies(),
        user=session['user'])

@directrice_bp.route('/connexions')
@dir_required
def connexions():
    return render_template('connexions.html',
        connexions=dm.get_connexions(),
        user=session['user'])

@directrice_bp.route('/export_excel')
@dir_required
def export_excel():
    """
    Exporte TOUTES les données dans le MÊME fichier Excel : Collectra_Donnees.xlsx
    À chaque clic, le fichier est réécrit avec les dernières données.
    Les ANOMALIES sont mises en évidence (rouge gras) + un onglet dédié.
    """
    try:
        import openpyxl
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        wb = openpyxl.Workbook()
        now = datetime.datetime.now().strftime("%d/%m/%Y à %H:%M")

        def bord():
            s = Side(style="thin")
            return Border(left=s, right=s, top=s, bottom=s)

        def hdr(cell, coul="4B6BFF"):
            cell.fill = PatternFill("solid", fgColor=coul)
            cell.font = Font(bold=True, color="FFFFFF", size=11)
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = bord()

        def cel(cell, pair=False, rouge=False):
            bg = "FFCCCC" if rouge else ("EEF2FF" if pair else "FFFFFF")
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.font = Font(size=10, color="CC0000" if rouge else "000000", bold=rouge)
            cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            cell.border = bord()

        # ─────────────────────────────────────────────
        # Onglet 1 : 📋 Journal — toutes les saisies
        # (avec colonne "Statut" et "Écart")
        # ─────────────────────────────────────────────
        ws = wb.active
        ws.title = "📋 Journal"
        ws.merge_cells("A1:N1")
        c = ws["A1"]
        c.value = f"📋 Journal d'activité COLLECTRA — Mis à jour le {now}"
        c.fill = PatternFill("solid", fgColor="4B6BFF")
        c.font = Font(bold=True, color="FFFFFF", size=13)
        c.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 30

        hdrs = ["Date", "Heure", "Nom AR", "Nom FR", "Palier",
                "Élément AR", "Élément FR", "Question",
                "Valeur saisie", "Unité", "Mode",
                "Recette (g)", "Écart", "Statut"]
        lgs = [11, 8, 14, 14, 10, 18, 20, 28, 13, 8, 10, 12, 10, 14]
        for i, (h, w) in enumerate(zip(hdrs, lgs), 1):
            hdr(ws.cell(2, i, h))
            ws.column_dimensions[get_column_letter(i)].width = w
        ws.freeze_panes = "A3"

        for r, s in enumerate(dm.get_toutes_saisies(), 3):
            rouge = bool(s.get("anomalie"))
            # Calcul de l'écart si recette présente
            ecart = ""
            try:
                if s.get("qte_recette"):
                    diff = float(s.get("valeur", 0)) - float(s.get("qte_recette", 0))
                    ecart = f"{'+' if diff > 0 else ''}{diff:g} g"
            except (ValueError, TypeError):
                ecart = ""
            statut = "⚠️ ANOMALIE" if rouge else "✓ OK"

            vals = [s.get("date", "")[:10], s.get("date", "")[11:16],
                    s.get("prenom_ar", ""), s.get("prenom_fr", ""), s.get("palier", ""),
                    s.get("element_nom_ar", ""), s.get("element_nom_fr", ""),
                    s.get("question_fr", ""), s.get("valeur", ""), s.get("unite", "g"),
                    s.get("mode", "saisie"), s.get("qte_recette", ""),
                    ecart, statut]
            for c2, v in enumerate(vals, 1):
                cel(ws.cell(r, c2, v), r % 2 == 0, rouge)

        # ─────────────────────────────────────────────
        # Onglet 2 : ⚠️ Anomalies (UNIQUEMENT les erreurs)
        # ─────────────────────────────────────────────
        ws_anom = wb.create_sheet("⚠️ Anomalies")
        ws_anom.merge_cells("A1:I1")
        ca = ws_anom["A1"]
        ca.value = f"⚠️ Anomalies détectées — {now}"
        ca.fill = PatternFill("solid", fgColor="E74C3C")
        ca.font = Font(bold=True, color="FFFFFF", size=14)
        ca.alignment = Alignment(horizontal="center", vertical="center")
        ws_anom.row_dimensions[1].height = 32

        hdrs_a = ["Date", "Heure", "Femme (AR)", "Femme (FR)",
                  "Élément", "Valeur saisie", "Recette attendue", "Écart", "Question"]
        lgs_a = [11, 8, 14, 14, 22, 13, 16, 12, 30]
        for i, (h, w) in enumerate(zip(hdrs_a, lgs_a), 1):
            hdr(ws_anom.cell(2, i, h), "E74C3C")
            ws_anom.column_dimensions[get_column_letter(i)].width = w
        ws_anom.freeze_panes = "A3"

        anomalies = [s for s in dm.get_toutes_saisies() if s.get("anomalie")]

        if not anomalies:
            ws_anom.merge_cells("A3:I3")
            cn = ws_anom["A3"]
            cn.value = "✅ Aucune anomalie détectée"
            cn.fill = PatternFill("solid", fgColor="EAF7EC")
            cn.font = Font(bold=True, color="27AE60", size=12)
            cn.alignment = Alignment(horizontal="center", vertical="center")
            ws_anom.row_dimensions[3].height = 30
        else:
            for r, s in enumerate(anomalies, 3):
                ecart = ""
                try:
                    if s.get("qte_recette"):
                        diff = float(s.get("valeur", 0)) - float(s.get("qte_recette", 0))
                        ecart = f"{'+' if diff > 0 else ''}{diff:g} g"
                except (ValueError, TypeError):
                    ecart = ""

                vals = [s.get("date", "")[:10], s.get("date", "")[11:16],
                        s.get("prenom_ar", ""), s.get("prenom_fr", ""),
                        s.get("element_nom_ar", ""),
                        f'{s.get("valeur", "")} {s.get("unite", "g")}',
                        f'{s.get("qte_recette", "")} g' if s.get("qte_recette") else "",
                        ecart,
                        s.get("question_fr", "")]
                for c2, v in enumerate(vals, 1):
                    cel(ws_anom.cell(r, c2, v), r % 2 == 0, rouge=True)

        # ─────────────────────────────────────────────
        # Onglet 3 : 👩 Femmes
        # ─────────────────────────────────────────────
        ws2 = wb.create_sheet("👩 Femmes")
        ws2.merge_cells("A1:F1")
        c2 = ws2["A1"]
        c2.value = f"👩 Femmes de la coopérative — {now}"
        c2.fill = PatternFill("solid", fgColor="6C3FD4")
        c2.font = Font(bold=True, color="FFFFFF", size=13)
        c2.alignment = Alignment(horizontal="center", vertical="center")
        for i, (h, w) in enumerate(zip(["ID", "Prénom AR", "Prénom FR", "Date entrée", "Rôle", "Nb saisies"],
                                       [8, 16, 16, 12, 20, 12]), 1):
            hdr(ws2.cell(2, i, h), "6C3FD4")
            ws2.column_dimensions[get_column_letter(i)].width = w

        saisies_par = {}
        for s in dm.get_toutes_saisies():
            k = s.get("prenom_fr", "")
            saisies_par[k] = saisies_par.get(k, 0) + 1

        for r, f in enumerate(FEMMES, 3):
            for c2, v in enumerate([f["id"], f["prenom_ar"], f["prenom_fr"],
                                     "—", "Femme de production",
                                     saisies_par.get(f["prenom_fr"], 0)], 1):
                cel(ws2.cell(r, c2, v), r % 2 == 0)

        # ─────────────────────────────────────────────
        # Onglet 4 : 🔗 Connexions
        # ─────────────────────────────────────────────
        ws_co = wb.create_sheet("🔗 Connexions")
        ws_co.merge_cells("A1:E1")
        cc = ws_co["A1"]
        cc.value = f"🔗 Historique connexions — {now}"
        cc.fill = PatternFill("solid", fgColor="3EC6E0")
        cc.font = Font(bold=True, color="FFFFFF", size=13)
        cc.alignment = Alignment(horizontal="center", vertical="center")
        for i, (h, w) in enumerate(zip(["Date", "Heure", "Nom AR", "Nom FR", "Action"],
                                       [11, 8, 16, 16, 22]), 1):
            hdr(ws_co.cell(2, i, h), "3EC6E0")
            ws_co.column_dimensions[get_column_letter(i)].width = w

        for r, co in enumerate(dm.get_connexions(), 3):
            d = co.get("date", "")
            vals = [d[:10], d[11:16], co.get("prenom_ar", ""), co.get("prenom_fr", ""), co.get("action", "")]
            for c2, v in enumerate(vals, 1):
                cel(ws_co.cell(r, c2, v), r % 2 == 0)

        # ─────────────────────────────────────────────
        # Onglet 5 : 📦 Recettes
        # ─────────────────────────────────────────────
        ws3 = wb.create_sheet("📦 Recettes")
        ws3.merge_cells("A1:G1")
        c3 = ws3["A1"]
        c3.value = f"📦 Produits et recettes — {now}"
        c3.fill = PatternFill("solid", fgColor="F39C12")
        c3.font = Font(bold=True, color="FFFFFF", size=13)
        c3.alignment = Alignment(horizontal="center", vertical="center")
        for i, (h, w) in enumerate(zip(["Code Produit", "Nom FR", "Nom AR", "Conditionnement",
                                       "Code Ingrédient", "Ingrédient", "Quantité (g)"],
                                      [12, 20, 18, 16, 14, 24, 12]), 1):
            hdr(ws3.cell(2, i, h), "F39C12")
            ws3.column_dimensions[get_column_letter(i)].width = w
        row3 = 3
        for prod in PRODUITS:
            recette = RECETTES.get(prod["code"], [])
            for i, (cp, qte) in enumerate(recette):
                pl = PLANTES_IDX.get(cp, {})
                vals = [prod["code"] if i == 0 else "",
                        prod["nom_fr"] if i == 0 else "",
                        prod["nom_ar"] if i == 0 else "",
                        prod.get("conditionnement", "") if i == 0 else "",
                        cp, pl.get("nom_fr", cp), qte]
                for c2, v in enumerate(vals, 1):
                    cel(ws3.cell(row3, c2, v), row3 % 2 == 0)
                row3 += 1

        # ─────────────────────────────────────────────
        # Sauvegarder dans le MÊME fichier
        # ─────────────────────────────────────────────
        FICHIER_FIXE = "Collectra_Donnees.xlsx"
        chemin = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), FICHIER_FIXE)
        wb.save(chemin)

        return send_file(chemin, as_attachment=True,
                         download_name=FICHIER_FIXE,
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    except Exception as e:
        return f"Erreur: {e}", 500
