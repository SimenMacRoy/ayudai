"""Génère le manuel utilisateur AyudAI au format .docx (Word)."""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Cm, Pt, RGBColor

OUT = Path(r"c:\Users\macroy.tchuilengsime\Documents\ayudai\docs\Manuel_Utilisateur_AyudAI.docx")

BRAND = RGBColor(0x00, 0x66, 0x66)
INK = RGBColor(0x0A, 0x0A, 0x0A)
MUTE = RGBColor(0x55, 0x5E, 0x68)
LINE = RGBColor(0xE0, 0xE3, 0xE7)
TINT = "E6F2F2"  # background hex (no #)


# ----------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------

def set_cell_bg(cell, hex_color: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tc_pr.append(shd)


def add_horizontal_line(paragraph) -> None:
    p_pr = paragraph._p.get_or_add_pPr()
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:color"), "006666")
    pbdr.append(bottom)
    p_pr.append(pbdr)


def style_doc(doc: Document) -> None:
    # Default body font
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(11)
    style.font.color.rgb = INK

    for hk, size in (("Heading 1", 22), ("Heading 2", 16), ("Heading 3", 13)):
        s = doc.styles[hk]
        s.font.name = "Calibri"
        s.font.size = Pt(size)
        s.font.color.rgb = BRAND
        s.font.bold = True

    # Page margins
    for section in doc.sections:
        section.left_margin = Cm(2.2)
        section.right_margin = Cm(2.2)
        section.top_margin = Cm(2.0)
        section.bottom_margin = Cm(2.0)


def add_cover(doc: Document) -> None:
    # Brand ribbon
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("AyudAI")
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = BRAND

    # Title
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(48)
    r = p.add_run("Manuel d’utilisation")
    r.font.size = Pt(40)
    r.font.bold = True
    r.font.color.rgb = INK

    p = doc.add_paragraph()
    r = p.add_run("Le reporting opérationnel, automatisé.")
    r.font.size = Pt(16)
    r.font.color.rgb = MUTE
    r.font.italic = True

    # Brand line
    line_p = doc.add_paragraph()
    line_p.paragraph_format.space_before = Pt(24)
    add_horizontal_line(line_p)

    # Promise box
    promise = doc.add_paragraph()
    promise.paragraph_format.space_before = Pt(36)
    r = promise.add_run(
        "Ce que vous tenez entre les mains est un guide pas-à-pas pour transformer "
        "vos fichiers Excel et CSV en rapports clairs, en plans d’action concrets, "
        "et en alertes qui se déclenchent toutes seules. "
        "Aucune compétence technique n’est requise : si vous savez ouvrir un tableur, "
        "vous saurez utiliser AyudAI."
    )
    r.font.size = Pt(12)
    r.font.color.rgb = INK

    # Footer of cover
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(60)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r = p.add_run("Édition d’avril 2026 · Version 1.0")
    r.font.size = Pt(9)
    r.font.color.rgb = MUTE

    doc.add_page_break()


def h1(doc, text):
    doc.add_heading(text, level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


def h3(doc, text):
    doc.add_heading(text, level=3)


def para(doc, text, bold=False, italic=False, color=None, size=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    if bold: r.font.bold = True
    if italic: r.font.italic = True
    if color: r.font.color.rgb = color
    if size: r.font.size = Pt(size)
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(text)
    return p


def numbered(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.add_run(text)
    return p


def callout(doc, label, text):
    """Coloured box for tips / warnings."""
    table = doc.add_table(rows=1, cols=1)
    cell = table.rows[0].cells[0]
    set_cell_bg(cell, TINT)
    cell.paragraphs[0].text = ""
    p = cell.paragraphs[0]
    r = p.add_run(f"{label}  ")
    r.font.bold = True
    r.font.color.rgb = BRAND
    r2 = p.add_run(text)
    r2.font.color.rgb = INK
    # Spacing after
    doc.add_paragraph()


def kv_table(doc, headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Light Grid Accent 1"
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = h
        for r in c.paragraphs[0].runs:
            r.font.bold = True
            r.font.color.rgb = BRAND
    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            t.rows[ri].cells[ci].text = val
    doc.add_paragraph()


# ----------------------------------------------------------------------
# content
# ----------------------------------------------------------------------

def build(doc: Document) -> None:
    add_cover(doc)

    # ------ TOC
    h1(doc, "Sommaire")
    sections = [
        "1. Bienvenue dans AyudAI",
        "2. Première connexion",
        "3. Découverte de l’interface",
        "4. Importer vos données",
        "5. Générer un rapport",
        "6. Lire un rapport et passer à l’action",
        "7. Discuter avec votre rapport",
        "8. Configurer des alertes proactives",
        "9. Programmer un envoi automatique",
        "10. Bonnes pratiques",
        "11. Questions fréquentes",
    ]
    for s in sections:
        bullet(doc, s)
    doc.add_page_break()

    # ------ 1. Welcome
    h1(doc, "1. Bienvenue dans AyudAI")
    para(doc,
         "AyudAI est votre co-pilote de reporting. Vous lui confiez vos fichiers "
         "(ventes, dépenses, opérations…), il vous rend en quelques secondes :")
    bullet(doc, "Un résumé exécutif en français clair.")
    bullet(doc, "Une liste d’actions concrètes, classées par urgence.")
    bullet(doc, "Une comparaison automatique avec votre rapport précédent.")
    bullet(doc, "Un PDF prêt à diffuser à votre équipe ou votre direction.")
    para(doc, "")
    para(doc,
         "AyudAI est conçu pour les responsables d’entreprise, les chefs de service "
         "et les contrôleurs de gestion qui n’ont ni le temps, ni l’envie, de jongler "
         "entre douze tableaux croisés dynamiques chaque lundi matin.")
    callout(doc, "💡 La promesse",
            "Vous ne lirez jamais un chiffre que AyudAI a inventé. "
            "Tous les nombres présentés dans vos rapports proviennent de vos propres données.")

    # ------ 2. Première connexion
    h1(doc, "2. Première connexion")
    h2(doc, "Créer votre compte")
    numbered(doc, "Ouvrez votre navigateur sur l’adresse fournie par votre administrateur (par exemple http://localhost:3000).")
    numbered(doc, "Cliquez sur « Get started » (ou « Démarrer » selon la langue).")
    numbered(doc, "Renseignez votre nom, votre e-mail professionnel, un mot de passe (8 caractères minimum) et le nom de votre organisation.")
    numbered(doc, "Validez. Vous êtes immédiatement connecté.")

    h2(doc, "Se connecter ensuite")
    para(doc,
         "Cliquez sur « Sign in » en haut à droite, puis saisissez votre e-mail et "
         "votre mot de passe. Votre session reste active plusieurs jours.")

    h2(doc, "Changer la langue")
    para(doc,
         "En haut à droite, un sélecteur permet de basculer entre français et anglais. "
         "Votre choix est mémorisé pour vos prochaines visites.")

    # ------ 3. Découverte
    h1(doc, "3. Découverte de l’interface")
    para(doc,
         "Une fois connecté, la barre supérieure vous donne accès à toute l’application :")

    kv_table(doc,
             ["Onglet", "À quoi ça sert"],
             [
                 ["Tableau de bord", "Vue d’ensemble de vos derniers rapports et indicateurs."],
                 ["Données", "Vos fichiers importés (CSV, Excel) et le bouton pour générer un rapport."],
                 ["Rapports", "L’historique de tous vos rapports."],
                 ["Planifications", "Les envois automatiques par e-mail (hebdomadaire, mensuel…)."],
                 ["Alertes", "Vos règles de surveillance proactive."],
             ])

    callout(doc, "🎨 Repère visuel",
            "La couleur verte foncée (sapin) est la couleur d’AyudAI. Quand vous la voyez, "
            "c’est qu’une action ou une information importante vous attend.")

    # ------ 4. Importer
    h1(doc, "4. Importer vos données")
    para(doc,
         "AyudAI accepte les fichiers tabulaires les plus courants : CSV (.csv) et Excel "
         "(.xlsx). Chaque fichier devient un « jeu de données » que vous pouvez réutiliser "
         "autant de fois que vous voulez.")

    h2(doc, "Comment importer")
    numbered(doc, "Allez dans l’onglet « Données ».")
    numbered(doc, "Cliquez sur la zone de dépôt et sélectionnez votre fichier (ou glissez-déposez-le directement).")
    numbered(doc, "L’upload prend quelques secondes. Le fichier apparaît dans la liste.")

    h2(doc, "Recommandations sur le format")
    bullet(doc, "Première ligne = noms de colonnes (ex. : region, produit, ca, date).")
    bullet(doc, "Évitez les cellules fusionnées et les en-têtes sur plusieurs lignes.")
    bullet(doc, "Mettez les dates dans une colonne dédiée et au format ISO (2026-04-28).")
    bullet(doc, "Les colonnes numériques doivent être strictement numériques (pas de « 12 € »).")

    callout(doc, "🛡️ Confidentialité",
            "Vos fichiers ne quittent jamais votre instance. Aucune donnée n’est partagée "
            "avec un service externe sans configuration explicite de votre administrateur.")

    # ------ 5. Générer un rapport
    h1(doc, "5. Générer un rapport")
    para(doc,
         "Une fois vos données importées, vous pouvez générer un rapport en deux clics.")

    numbered(doc, "Dans l’onglet « Données », cliquez sur le bouton « Générer un rapport » à côté du fichier choisi.")
    numbered(doc, "Donnez un titre à votre rapport (ex. : « Ventes mars 2026 »).")
    numbered(doc, "Choisissez un profil métier (voir tableau ci-dessous).")
    numbered(doc, "Validez. Le rapport se prépare en arrière-plan ; vous êtes redirigé vers son détail.")

    h2(doc, "Choisir le bon profil métier")
    para(doc,
         "Le profil ajuste la sensibilité d’AyudAI : ce qui sera considéré comme « stable », "
         "« à surveiller » ou « critique » dépend de votre métier.")

    kv_table(doc,
             ["Profil", "Pour qui ?", "Sensibilité aux variations"],
             [
                 ["Auto", "Cas général, démonstration", "Équilibrée (±5 % stable, ≥ 25 % critique)"],
                 ["Finance", "DAF, contrôle de gestion", "Stricte (±2 % stable, ≥ 15 % critique)"],
                 ["Ops", "Opérations, supply chain, terrain", "Tolérante (±10 % stable, ≥ 40 % critique)"],
                 ["Management", "Comité de direction", "Synthétique, ton exécutif"],
             ])

    callout(doc, "⏱️ Combien de temps ?",
            "Un rapport sur un fichier classique (quelques milliers de lignes) est prêt en moins "
            "de 10 secondes. Les fichiers très volumineux peuvent demander une minute.")

    # ------ 6. Lire un rapport
    h1(doc, "6. Lire un rapport et passer à l’action")
    para(doc,
         "Quand le statut passe de « En cours » à « Terminé », votre rapport s’affiche. "
         "Voici comment le lire de haut en bas.")

    h2(doc, "L’en-tête")
    para(doc,
         "Vous y trouvez le titre du rapport, son statut, la date de génération, le profil "
         "utilisé, et un bouton « Télécharger ↓ » qui produit un PDF prêt à diffuser.")

    h2(doc, "Les alertes déclenchées (bandeau ambré)")
    para(doc,
         "Si une de vos règles d’alerte (voir chapitre 8) a été franchie, un bandeau orange "
         "apparaît juste sous l’en-tête. Il liste les indicateurs concernés et la valeur observée.")

    h2(doc, "Le plan d’action")
    para(doc,
         "C’est le cœur du rapport. Une à six cartes vous indiquent quoi faire, dans quel ordre :")
    bullet(doc, "Critique (rouge) : à traiter immédiatement.")
    bullet(doc, "À surveiller (orange) : à valider dans la semaine.")
    bullet(doc, "Information (bleu) : tendance positive ou point notable.")
    para(doc,
         "Sous chaque action, le bouton « Pourquoi ? » dévoile la preuve : la colonne, "
         "la métrique, la valeur précédente, la valeur actuelle, et la variation en %. "
         "Vous voyez exactement d’où vient la recommandation — rien n’est inventé.")

    h2(doc, "Le résumé exécutif")
    para(doc,
         "En quelques phrases, AyudAI vous donne le « titre de presse » du rapport, "
         "les points clés, les risques, et les recommandations. Idéal pour le copier-coller "
         "dans un e-mail à votre direction.")

    h2(doc, "Les indicateurs détaillés")
    para(doc,
         "Plus bas, un tableau présente, pour chaque colonne numérique : minimum, maximum, "
         "moyenne, médiane et somme. Pratique pour creuser un point précis.")

    # ------ 7. Discuter
    h1(doc, "7. Discuter avec votre rapport")
    para(doc,
         "Tout en bas de chaque rapport, un panneau « Demande à ton rapport » vous permet "
         "de poser des questions en français (ou en anglais) et d’obtenir une réponse "
         "instantanée.")

    h2(doc, "Exemples de questions qui fonctionnent")
    bullet(doc, "« Quelle est la somme du revenue ? »")
    bullet(doc, "« Top region ? »")
    bullet(doc, "« Maximum de units_sold ? »")
    bullet(doc, "« Pourquoi cette tendance ? »")
    bullet(doc, "« Évolution de revenue ? »")
    bullet(doc, "« Combien de lignes ? »")

    h2(doc, "Comment ça marche")
    para(doc,
         "AyudAI reconnaît votre intention et va chercher la réponse directement dans les "
         "métriques de votre rapport. Sous chaque réponse, vous voyez l’étiquette « depuis "
         "les métriques », qui certifie que le chiffre est bien le vôtre.")

    callout(doc, "💬 Astuce",
            "Trois suggestions cliquables sont proposées sous le champ de saisie. "
            "Cliquez dessus pour démarrer rapidement.")

    para(doc,
         "Toutes vos questions et réponses sont sauvegardées. Vous les retrouvez en "
         "rouvrant le rapport plus tard.")

    # ------ 8. Alertes
    h1(doc, "8. Configurer des alertes proactives")
    para(doc,
         "Une alerte est une règle de surveillance : « Préviens-moi par e-mail dès que… ». "
         "À chaque rapport généré, AyudAI vérifie automatiquement si la règle est franchie.")

    h2(doc, "Créer une règle d’alerte")
    numbered(doc, "Allez dans l’onglet « Alertes ».")
    numbered(doc, "Choisissez le jeu de données à surveiller.")
    numbered(doc, "Donnez un nom parlant (ex. : « Chute du chiffre d’affaires »).")
    numbered(doc, "Sélectionnez la colonne (ex. : revenue), l’indicateur (somme, moyenne, variation…) et l’opérateur (>, <, ≥, …).")
    numbered(doc, "Indiquez le seuil et les destinataires e-mail (séparés par des virgules).")
    numbered(doc, "Cliquez sur « Créer l’alerte ».")

    h2(doc, "Quelques exemples utiles")
    kv_table(doc,
             ["Objectif", "Configuration"],
             [
                 ["Être alerté si le CA chute de plus de 10 %", "revenue · variation % · < · −10"],
                 ["Surveiller un seuil minimum de marge", "margin · moyenne · < · 25"],
                 ["Détecter un pic de retours produits", "returns · somme · > · 100"],
                 ["S’assurer qu’on a bien reçu les données", "(n’importe) · nombre de lignes · ≥ · 1"],
             ])

    h2(doc, "Mettre en pause ou supprimer")
    para(doc,
         "Sur la liste, le bouton vert « actif » bascule en gris « en pause » d’un clic. "
         "Le bouton « Supprimer » retire définitivement la règle.")

    callout(doc, "📧 Quand vous recevez une alerte",
            "L’e-mail est court et focalisé : nom de la règle, valeur observée, lien vers "
            "le rapport concerné. Pas de PDF en pièce jointe pour ne pas surcharger votre boîte.")

    # ------ 9. Planifications
    h1(doc, "9. Programmer un envoi automatique")
    para(doc,
         "Pour recevoir un rapport tous les lundis à 8 h, ou le 1er de chaque mois, "
         "utilisez les planifications.")

    numbered(doc, "Allez dans l’onglet « Planifications ».")
    numbered(doc, "Choisissez le jeu de données et donnez un nom à la planification.")
    numbered(doc, "Indiquez la fréquence avec une expression cron (un assistant est prévu, voir exemples ci-dessous).")
    numbered(doc, "Listez les destinataires e-mail.")
    numbered(doc, "Validez.")

    h2(doc, "Exemples d’expressions cron")
    kv_table(doc,
             ["Quand", "Expression"],
             [
                 ["Tous les lundis à 8 h", "0 8 * * MON"],
                 ["Le 1er de chaque mois à 7 h", "0 7 1 * *"],
                 ["Tous les jours ouvrés à 18 h", "0 18 * * MON-FRI"],
                 ["Toutes les heures", "0 * * * *"],
             ])

    para(doc,
         "Au moment programmé, AyudAI génère un nouveau rapport sur les données du jeu "
         "et l’envoie automatiquement à chaque destinataire, PDF en pièce jointe.")

    # ------ 10. Bonnes pratiques
    h1(doc, "10. Bonnes pratiques")
    bullet(doc, "Importez vos données régulièrement (chaque semaine ou chaque mois) pour que les comparaisons aient du sens.")
    bullet(doc, "Donnez à vos rapports des titres datés (« Ventes S14-2026 » plutôt que « Rapport »).")
    bullet(doc, "Utilisez le profil Finance pour les comités de direction : il est plus exigeant et fait remonter les vrais signaux faibles.")
    bullet(doc, "Créez une alerte par indicateur critique de votre activité, pas dix sur tout : la pertinence prime sur la quantité.")
    bullet(doc, "Avant un rendez-vous important, posez 3 ou 4 questions au panneau « Demande à ton rapport » : vous arriverez avec les bons chiffres en tête.")

    # ------ 11. FAQ
    h1(doc, "11. Questions fréquentes")

    h3(doc, "Mes données sont-elles confidentielles ?")
    para(doc,
         "Oui. Vos fichiers restent dans votre instance AyudAI. Aucun envoi externe "
         "n’a lieu sans configuration explicite par votre administrateur.")

    h3(doc, "Pourquoi mon premier rapport n’a-t-il pas d’actions chiffrées ?")
    para(doc,
         "Les comparaisons (« +10 % vs précédent ») nécessitent un rapport antérieur. "
         "Dès le deuxième rapport sur le même jeu de données, les actions de comparaison apparaissent.")

    h3(doc, "Qu’est-ce qui distingue une « alerte » d’une « action » ?")
    para(doc,
         "Une action est une recommandation déduite de votre rapport. Une alerte est une "
         "règle que vous avez vous-même définie à l’avance, qui se déclenche quand un seuil "
         "est franchi. Les deux peuvent coexister sur le même rapport.")

    h3(doc, "AyudAI peut-il halluciner un chiffre ?")
    para(doc,
         "Non. Les chiffres affichés (dans les actions, les alertes, les réponses du chat, "
         "les tableaux) proviennent tous d’un calcul déterministe sur vos données. "
         "L’intelligence artificielle ne sert qu’à reformuler en langage naturel.")

    h3(doc, "Je n’ai pas reçu mon e-mail d’alerte. Que faire ?")
    para(doc,
         "Vérifiez d’abord que la règle est bien « active » sur la page Alertes. Si oui, "
         "contactez votre administrateur : la configuration du serveur d’envoi e-mail est de "
         "son ressort. L’alerte reste de toute façon visible sur la page du rapport concerné.")

    h3(doc, "Comment partager un rapport avec un collègue ?")
    para(doc,
         "Cliquez sur « Télécharger ↓ » en haut du rapport pour obtenir un PDF, et "
         "envoyez-le par e-mail. Pour un partage récurrent, créez plutôt une planification "
         "(chapitre 9).")

    h3(doc, "Mon mot de passe ne fonctionne plus.")
    para(doc,
         "Recréez votre compte depuis la page d’accueil ou contactez votre administrateur. "
         "En version d’évaluation, l’historique peut être réinitialisé lors des mises à jour.")

    # ------ Closing
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(36)
    add_horizontal_line(p)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Bon rapport. 📊")
    r.font.size = Pt(14)
    r.font.bold = True
    r.font.color.rgb = BRAND


def main() -> None:
    doc = Document()
    style_doc(doc)
    build(doc)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))
    print(f"OK -> {OUT}")


if __name__ == "__main__":
    main()
