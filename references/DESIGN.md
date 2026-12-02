---
name: Les Détectives du Grand Livre
description: Tableau de bord MLOps dont chaque panneau se lit comme le bilan imprimé d'une société anonyme, avec une feuille blanche, de l'encre, des filets et un seul accent pour l'actif.
colors:
  vert-bouteille: "#0f5c4a"
  vert-bouteille-lavis: "#e4eeea"
  rouge-perte: "#9b2c1f"
  rouge-perte-lavis: "#f8ebe8"
  encre: "#1b1d22"
  encre-2: "#4a4f58"
  encre-3: "#676c75"
  filet: "#c9ccd1"
  filet-doux: "#e3e5e8"
  feuille: "#ffffff"
  feuille-grise: "#f5f6f4"
typography:
  display:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "clamp(2.5rem, 4.6vw, 3.75rem)"
    fontWeight: 500
    lineHeight: 1
    letterSpacing: "-0.03em"
    fontFeature: "'tnum', 'lnum'"
  headline:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.875rem"
    fontWeight: 650
    lineHeight: 1.1
    letterSpacing: "-0.015em"
    fontVariation: "'wdth' 106"
  title:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 650
    lineHeight: 1.2
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 106"
  title-sm:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 650
    lineHeight: 1.3
  figure:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "2rem"
    fontWeight: 500
    lineHeight: 1.1
    letterSpacing: "-0.02em"
    fontFeature: "'tnum', 'lnum'"
  body:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 400
    lineHeight: 1.5
    fontFeature: "'lnum'"
  galley:
    fontFamily: "'Source Serif 4 Variable', 'Source Serif 4', Georgia, 'Times New Roman', serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.68
  wordmark:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.01em"
    fontVariation: "'wdth' 108"
  meta:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "'Archivo Variable', 'Archivo', ui-sans-serif, system-ui, sans-serif"
    fontSize: "0.75rem"
    fontWeight: 600
    lineHeight: 1.2
    letterSpacing: "0.05em"
    fontVariation: "'wdth' 75"
rounded:
  none: "0px"
spacing:
  s1: "4px"
  s2: "8px"
  s3: "12px"
  s4: "16px"
  s5: "24px"
  s6: "32px"
  s7: "48px"
  s8: "64px"
  gutter: "clamp(16px, 3vw, 32px)"
  sidebar: "252px"
  workspace-max: "1320px"
components:
  button-primary:
    backgroundColor: "{colors.encre}"
    textColor: "{colors.feuille}"
    rounded: "{rounded.none}"
    padding: "10px 14px"
  button-primary-hover:
    backgroundColor: "#33363d"
  button-secondary:
    backgroundColor: "{colors.feuille}"
    textColor: "{colors.encre}"
    rounded: "{rounded.none}"
    padding: "10px 14px"
  button-secondary-hover:
    backgroundColor: "{colors.feuille-grise}"
  button-quiet:
    textColor: "{colors.encre-2}"
    rounded: "{rounded.none}"
    padding: "6px 8px"
  button-quiet-hover:
    backgroundColor: "{colors.feuille-grise}"
    textColor: "{colors.encre}"
  button-quiet-danger:
    textColor: "{colors.rouge-perte}"
  button-quiet-danger-hover:
    backgroundColor: "{colors.rouge-perte-lavis}"
  input:
    backgroundColor: "{colors.feuille}"
    textColor: "{colors.encre}"
    rounded: "{rounded.none}"
    padding: "8px 10px"
  button-link:
    textColor: "{colors.encre}"
    padding: "0"
  button-link-hover:
    textColor: "{colors.vert-bouteille}"
  sidebar:
    backgroundColor: "{colors.feuille-grise}"
    padding: "24px 16px 16px"
    width: "{spacing.sidebar}"
  nav-link:
    textColor: "{colors.encre-2}"
    rounded: "{rounded.none}"
    padding: "9px 8px"
  nav-link-hover:
    backgroundColor: "{colors.feuille}"
    textColor: "{colors.encre}"
  nav-link-active:
    backgroundColor: "{colors.feuille}"
    textColor: "{colors.encre}"
  nav-count:
    textColor: "{colors.vert-bouteille}"
  panel:
    backgroundColor: "{colors.feuille}"
    padding: "12px 0 0"
---

# Design System: Les Détectives du Grand Livre

## Overview

**Creative North Star: "Le bilan imprimé de société anonyme"**

Le site est un tableau de bord (demande explicite de l'utilisateur, 2 décembre 2026, qui remplace le refus initial de la barre latérale), mais chaque panneau se lit comme une page du rapport annuel d'une société anonyme du début du siècle, celle-là même dont les assemblées générales nourrissent les données. Chaque phase de la compétition est un poste du bilan, chaque modèle une ligne du registre, chaque score un chiffre aligné dans une colonne à filets. La structure tient entièrement à la typographie et aux filets : feuille blanche, encre presque noire, filets gris, et un seul vert bouteille réservé à ce qui est actif.

La coquille est celle d'un tableau de bord : une barre latérale en feuille grise (marque, navigation, statut de l'API) et un espace de travail découpé en panneaux. Mais un panneau n'est pas une carte : c'est un bloc ouvert par un filet d'encre, sans fond, sans bordure ni ombre. La densité reste celle d'un document comptable : tableaux à filets, colonnes chiffrées alignées à droite en chiffres tabulaires, en-têtes de colonnes en petites capitales condensées. Le texte d'archive change de registre : il est composé en serif de texte, en galée, à 68 caractères par ligne, pour être lu et vérifié.

Le rejet confirmé par la direction est le tableau de bord SaaS : cartes de KPI à ombre, pastilles arrondies, dégradés. Rien ne flotte, rien n'est arrondi, rien n'a d'ombre portée.

**Key Characteristics:**
- Feuille blanche, encre, filets ; un seul accent vert bouteille, réservé à l'actif.
- Barre latérale en feuille grise séparée par un filet ; panneaux ouverts par un filet d'encre, jamais encadrés.
- Filet simple entre les lignes ; double filet sous un total, sous la marque et sous le modèle actif.
- Chiffres tabulaires partout où un nombre se compare à un autre.
- Une grotesque (Archivo) pour l'interface, une serif de texte (Source Serif 4) pour les passages d'archive.
- Angles vifs partout, aucune ombre, aucune carte.
- Un seul mouvement signifiant : le double filet qui glisse vers le nouveau modèle actif à la promotion.

## Colors

Une palette d'imprimerie : encre et papier, un vert bouteille pour l'actif, un rouge de perte pour ce qui est négatif ou destructif.

### Primary
- **Vert bouteille** (`vert-bouteille`) : la seule couleur d'accent. Elle marque l'actif et rien d'autre : le double filet sous le score officiel de chaque poste et sous la ligne du modèle actif, la mention « actif », le compteur « 3/3 actifs » de la navigation, le point de statut quand l'API est connectée, les spans d'acteurs annotés, la diagonale d'une matrice de confusion, le verdict juste, l'anneau de focus et le curseur de saisie. Elle signale aussi le candidat à l'actif dans un poste : l'écart du meilleur modèle du registre et le soulignement du lien « Promouvoir ».
- **Lavis vert** (`vert-bouteille-lavis`) : le fond des spans d'acteurs dans la galée, de la diagonale des matrices et de la sélection de texte.

### Secondary
- **Rouge de perte** (`rouge-perte`) : couleur sémantique, pas un second accent. Elle signale un écart négatif à l'actif (écrit entre parenthèses comptables, « (0,303) »), l'action « Supprimer », le verdict faux, les spans prédits par le modèle (soulignement tireté) et les messages d'erreur.
- **Lavis rouge** (`rouge-perte-lavis`) : fond des alertes et survol du bouton de suppression.

### Neutral
- **Encre** (`encre`) : texte courant, titres, bouton principal, filets forts (ouverture d'un panneau, haut des tableaux et du bilan, double filet de la marque et des totaux), barres des distributions.
- **Encre seconde** (`encre-2`) : chapeaux, paramètres, en-têtes de colonnes, liens de navigation au repos, liens d'en-tête de panneau.
- **Encre tierce** (`encre-3`) : métadonnées, notes de bas de poste, contexte autour du passage annoté, placeholders, barres secondaires.
- **Filet** (`filet`) : filet droit de la barre latérale, bordure de l'onglet courant, filets sous les en-têtes de tableau, séparation des postes, bordure des champs, score vide, tireté de l'alerte d'un poste.
- **Filet doux** (`filet-doux`) : filet entre les lignes d'un tableau et entre les termes d'une liste de faits.
- **Feuille** (`feuille`) : le fond de l'espace de travail et de l'onglet courant.
- **Feuille grise** (`feuille-grise`) : le fond de la barre latérale ; survol et sélection d'une ligne, fond du panneau d'entraînement, des blocs de code et des boutons secondaires survolés.

### Named Rules
**The Seul-Actif Rule.** Le vert bouteille ne sert qu'à désigner ce qui est actif, juste, focalisé, ou ce qui devrait devenir actif (l'écart et le lien « Promouvoir » d'un poste). Un élément décoratif, un lien ordinaire ou un bouton d'action pleine surface ne le prend jamais. Le bouton principal est à l'encre, pas au vert.

**The Parenthèses Rule.** Une perte s'écrit comme en comptabilité : entre parenthèses, en rouge de perte, sans signe moins. Un gain s'écrit avec un « + » explicite, à l'encre dans le registre ; dans l'alerte d'un poste, où il désigne le candidat à l'actif, il passe au vert bouteille.

## Typography

**Display Font:** Archivo Variable (repli Archivo, ui-sans-serif, system-ui)
**Body Font:** Archivo Variable pour l'interface ; Source Serif 4 Variable (repli Georgia, Times New Roman) pour les passages d'archive
**Label/Mono Font:** Archivo en chasse condensée pour les libellés ; ui-monospace (SF Mono, Menlo) pour le code

**Character:** Une grotesque d'imprimerie dont on joue la chasse (élargie à 106-108 % pour les titres et la marque, condensée à 75-85 % pour les libellés) face à une serif de texte à taille optique pour les archives. Tous les nombres sont en chiffres alignés ; ceux qui se comparent sont tabulaires.

### Hierarchy
- **Display** (500, clamp(2.5rem, 4.6vw, 3.75rem), interligne 1, tabulaire) : le score officiel de chaque poste du bilan, doublement souligné en vert. Rien d'autre.
- **Figure** (500, 1.5 à 2rem, approche -0.02em, tabulaire) : les totaux (2rem en page Statistiques, 1.5rem dans un panneau du tableau de bord), le score principal d'une fiche de modèle, le verdict d'un essai.
- **Headline** (650, 1.875rem, interligne 1.1, chasse 106 %) : le titre de page dans `.page-head` (« Tableau de bord », « Modèles »). Même taille pour les pages construites sur `.section-head` (Données, Statistiques, Essai) et la fiche d'un modèle (`.page-title`) ; 1.625rem sous 760px.
- **Title** (650, 1.375rem, interligne 1.2, chasse 106 %) : les titres de section des pages de détail (« Évaluation », « Documents »).
- **Title-sm** (650, 1.0625rem, interligne 1.3) : titre d'un panneau (`.panel-head h2`), intitulé d'un poste du bilan, titre d'un état vide. Les sous-titres d'une grille à trois colonnes descendent à 0.9375rem.
- **Wordmark** (700, 1.0625rem, chasse 108 %, approche -0.01em) : le nom du site en tête de la barre latérale, au-dessus de l'exercice en Meta.
- **Body** (400, 0.9375rem, interligne 1.5) : texte d'interface, cellules, liens de navigation (500 au repos, 650 pour la page courante). Chapeaux limités à 70-72ch.
- **Galley** (400, 1.0625rem, interligne 1.68, max 68ch, césure automatique) : le passage d'archive, et lui seul.
- **Meta** (400, 0.8125rem) : notes sous les postes et les panneaux, alerte d'un poste, liens d'en-tête de panneau, statut de l'API, dates, compteurs.
- **Label** (600, 0.75rem, approche 0.05em, chasse 75 %, capitales) : en-têtes de colonnes, libellés de champs, intitulés des totaux. Les titres de groupes du registre (« PHASE 1 · RELATION CAUSALE ») suivent la même voix à 0.8125rem, chasse 80 %, posés sur un filet d'encre.

### Named Rules
**The Deux-Registres Rule.** La serif est réservée au texte d'archive. L'interface, les chiffres et les titres sont en Archivo ; un passage de 1907 n'est jamais composé en grotesque.

**The Colonne-Chiffrée Rule.** Tout nombre qui se compare à un autre est en chiffres tabulaires et aligné à droite ; la virgule décimale française est conservée (« 0,719 »).

## Layout

**La coquille.** `.shell` est une grille à deux colonnes : barre latérale de 252px, espace de travail fluide (`minmax(0, 1fr)`), sur toute la hauteur de la fenêtre. La barre latérale (`.sidebar`) est collante, haute de 100vh, en feuille grise, séparée de l'espace de travail par un filet gris de 1px ; elle empile de haut en bas la marque (`.wordmark`), la navigation (`.side-nav`) et, poussé en bas, le pied (`.side-foot`) qui porte le statut de l'API au-dessus d'un filet gris. Le panneau de connexion à l'API s'ouvre au-dessus du statut.

**L'espace de travail.** `.workspace` est plafonné à 1320px, avec 32px en haut, 64px en bas et la gouttière fluide clamp(16px, 3vw, 32px) sur les côtés. Il s'ouvre sur un `.page-head` : titre et chapeau à gauche, action principale (« Entraîner un modèle ») alignée en bas à droite, 24px en dessous.

**Les panneaux.** Un `.panel` est un bloc posé à 24px du précédent, ouvert par un filet d'encre de 1px, 12px au-dessus de son en-tête. `.panel-head` aligne sur la ligne de base le titre (Title-sm) à gauche et, à droite, un lien de renvoi (« Tout le registre », « Parcourir ») ou un compteur en Meta. Les panneaux se rangent dans `.dash-grid` : deux colonnes égales séparées de 32px (sans espace vertical), ou `.dash-grid.three`, trois colonnes avec 24px × 32px d'espacement.

**Le tableau de bord** (`TableauDeBord`) suit cet ordre : « Modèles actifs » pleine largeur (les trois postes du bilan) ; puis, en `.dash-grid`, « Derniers entraînements » (six modèles en tableau compact) à côté de « Données » (totaux compacts et une note) ; puis « Étiquettes par phase », une `.dash-grid.three` de distributions compactes. Le registre complet vit sur la page Modèles.

**Les autres pages.** Le rythme vertical suit l'échelle de 4 à 64px (s1 à s8) : 48px entre sections, 16px entre un titre de section et son contenu. Les pages de lecture (Données, Essai) passent à deux colonnes : liste à gauche, lecteur collant à droite (ratio 1.05/1 ou 1.2/1, espacement 32px). Les statistiques utilisent une grille auto-fit de colonnes d'au moins 380px.

**Responsive.**
- Sous 960px : les `.dash-grid` (deux et trois colonnes) et les doubles colonnes de lecture s'empilent ; le lecteur cesse d'être collant.
- Sous 900px : la coquille passe à une colonne et la barre latérale devient une barre du haut, statique, sur fond feuille grise, fermée par un filet gris en bas. La marque tient sur une ligne au-dessus de son double filet ; les onglets se rangent en ligne avec retour (deux lignes à 390px), padding 6px 10px ; le compteur d'actifs disparaît ; le statut de l'API suit, et son panneau s'ouvre en dessous.
- Sous 760px : les trois postes s'empilent avec des filets horizontaux, les totaux (compacts compris) passent à deux colonnes, les colonnes Paramètres, Date et « Entraîné » disparaissent (`.hide-sm`), les actions du registre descendent sous le nom du modèle, l'action principale du `.page-head` passe sous le chapeau.

## Elevation & Depth

Le système est plat. Aucune ombre portée : la profondeur est remplacée par la hiérarchie des filets, et par un seul aplat tonal, la feuille grise de la barre latérale. Un filet d'encre ouvre un bloc (un panneau, le haut d'un tableau, du bilan, du lecteur, d'un avis), un filet gris sépare, un filet doux sépare les lignes, un double filet clôt un total ou désigne l'actif. Les seuls éléments superposés (panneau de connexion à l'API, toast) sont posés à plat, bordés d'un filet d'encre, sans ombre.

### Named Rules
**The Filet-Pas-Ombre Rule.** On sépare par un filet, jamais par une ombre ou un fond de carte. Un panneau du tableau de bord n'a ni fond ni cadre : seulement son filet d'encre au-dessus. Le soulignement des spans annotés utilise un trait intérieur de 2px, ce qui reste un filet, pas une élévation.

**The Double-Filet Rule.** Le double filet (4 à 5px, `double`) a deux sens et deux seulement. À l'encre, il clôt : sous la marque, sous une rangée de totaux, sous un reçu d'essai. Au vert bouteille, il désigne l'actif : sous le score officiel d'un poste, sous le score principal d'une fiche, sous la ligne du modèle actif dans le registre.

## Shapes

Angles vifs sans exception (`rounded.none`) : boutons, onglets, champs, panneaux, barres, et même le point de statut de l'API, qui est un petit carré bordé. Les formes sont des rectangles et des traits : barres horizontales pleines de 10px de haut pour les distributions, filets pleins, doubles ou tiretés. Le tireté a un sens précis : la prédiction d'un modèle sur le texte (rouge de perte), une ligne en cours de chargement (gris), ou l'alerte qui détache un conseil sous un poste (gris).

## Components

### Buttons
Des boutons de composteur : rectangulaires, pleins, sans fioriture.
- **Shape:** angles vifs (0px), filet d'encre de 1px.
- **Primary:** fond encre, texte feuille, 600 à 0.875rem, padding 10px 14px. Un seul par zone : « Entraîner un modèle » dans le `.page-head`, « Entraîner et évaluer », « Se connecter ».
- **Hover / Focus:** le fond s'éclaircit légèrement au survol, passe au noir à l'appui (transition de couleur 150ms) ; le focus clavier est un contour vert bouteille de 2px décalé de 2px.
- **Secondary:** fond feuille, texte encre, même filet ; survol en feuille grise.
- **Quiet:** sans fond ni bordure, texte encre seconde, 500, padding 6px 8px ; survol en feuille grise. C'est le bouton des actions de ligne (« Promouvoir » dans le registre), des annulations et du statut de l'API. Sa variante danger (« Supprimer ») est en rouge de perte, survol en lavis rouge.
- **Link (`.btn.link`):** un bouton qui se lit comme un lien souligné : sans fond, sans bordure, sans padding, texte encre en 650, soulignement vert bouteille de 2px décalé de 4px ; au survol le texte passe au vert ; désactivé, il passe à l'encre tierce. Réservé à l'action « Promouvoir » dans l'alerte d'un poste.
- **Disabled:** fond filet doux, bordure filet, texte encre tierce.

### Inputs / Fields
- **Style:** fond feuille, filet gris de 1px avec le bord inférieur renforcé en encre tierce, comme une ligne de formulaire à remplir ; angles vifs ; padding 8px 10px.
- **Label:** au-dessus du champ, dans la voix Label (capitales condensées, encre seconde) ; aide en dessous en Meta.
- **Focus:** contour vert bouteille de 2px collé au champ, bordure vert bouteille.
- **Error:** message dans une alerte en lavis rouge sous le formulaire.

### Navigation (barre latérale)
- **Marque (`.wordmark`):** le nom en Wordmark, l'exercice en Meta encre seconde, fermés par un double filet d'encre de 4px ; c'est un lien vers le tableau de bord, sans soulignement.
- **Liens (`.side-nav a`):** pile verticale espacée de 2px ; chaque lien est une rangée (libellé à gauche, compteur à droite) en encre seconde 500, padding 9px 8px, bordure transparente de 1px. Survol : texte encre sur fond feuille. Page courante (`aria-current="page"`) : texte encre en 650 sur fond feuille, bordé d'un filet gris, comme une fiche tirée du classeur. Transitions de couleur, fond et bordure à 150ms.
- **Compteur (`.nav-count`):** « 3/3 actifs » à côté de « Modèles », 0.75rem 500 en vert bouteille, tabulaire ; masqué sous 900px.
- **Pied (`.side-foot`):** poussé en bas de la barre, au-dessus d'un filet gris ; il porte le statut de l'API (point carré vert quand connectée, bordé d'encre tierce sinon, pointillé pendant la recherche) dont le libellé est un bouton quiet aligné à gauche qui ouvre le panneau de connexion.
- **Mobile (≤ 900px):** barre du haut ; onglets en ligne avec retour à la ligne, la page courante garde son fond feuille et son filet.

### Panneau (`.panel`)
Un bloc du tableau de bord : filet d'encre de 1px au-dessus, 12px d'air, puis `.panel-head` (titre Title-sm à gauche, lien de renvoi ou compteur en Meta encre seconde à droite, 12px au-dessus du contenu). Pas de fond, pas de cadre. Un bilan posé dans un panneau perd son propre filet supérieur pour ne pas le doubler. Une note sous le contenu (`.panel-note`) est en Meta encre tierce.

### Registre (tableau à filets)
Le composant central. En-têtes de colonnes en Label sur un filet gris ; lignes séparées par un filet doux, padding 10px 12px, première et dernière colonnes collées aux marges ; colonnes chiffrées alignées à droite en tabulaire ; survol de ligne en feuille grise. Le modèle actif est en gras (nom et score) et porte la mention « actif » en vert bouteille. Un pied de tableau « Total » s'ouvre sur un filet d'encre.
- **Compact (`.ledger.compact`):** la variante des panneaux du tableau de bord : lignes resserrées (7px en haut et en bas), score à 0.9375rem. Elle sert à la liste des derniers entraînements (modèle, phase, score, date) et aux mini-distributions d'étiquettes (étiquette, effectif, part, barre).

### Poste du bilan (signature)
Trois colonnes égales, une par phase, séparées par des filets gris verticaux : intitulé en Title-sm, nom du modèle actif en encre seconde, score officiel en Display souligné d'un double filet vert de 5px, puis une note en Meta qui nomme toujours la métrique et le jeu d'évaluation. Sans modèle, le score vide et son double filet passent en gris filet.
- **Alerte du poste (`.poste-hint`):** quand un modèle du registre fait mieux que l'actif, une ligne poussée en bas du poste, ouverte par un filet gris tireté : « Mieux au registre : [nom du modèle] +0,065 » en Meta encre seconde, l'écart en vert bouteille 600, puis l'action `.btn.link` « Promouvoir ». Les deux parties se répartissent sur la largeur et passent à la ligne quand la place manque.

### Solde glissant (signature)
Le double filet vert de 4px qui marque la ligne active du registre est un seul trait positionné, pas une bordure de ligne. À la promotion, il glisse vers la nouvelle ligne active en 200ms (`cubic-bezier(0.16, 1, 0.3, 1)`). C'est le seul déplacement du site ; il est coupé quand l'utilisateur demande moins de mouvement.

### Galée (passage d'archive)
Texte en Source Serif 4, 68ch, césure automatique. Le contexte autour du passage annoté est en encre tierce, le passage en encre. Les spans d'acteurs annotés sont sur lavis vert avec un trait vert de 2px en pied ; les spans prédits sont soulignés d'un tireté rouge de perte de 2px. Une légende au-dessus reprend chaque marque en échantillon.

### Totaux et reçus
Rangées de chiffres entre un filet d'encre en haut et un double filet d'encre en bas : intitulés en Label, valeurs en Figure, cellules séparées par des filets gris verticaux. Le reçu d'un essai suit le même cadre.
- **Compact (`.totaux.compact`):** dans un panneau, quatre colonnes, double filet de 4px, valeurs à 1.5rem ; deux colonnes sous 760px.

### Avis et messages
- **Avis** (« L'API est nécessaire ») : entre un filet d'encre et un filet gris, 80ch au plus, bloc de code sur feuille grise avec un filet d'encre à gauche.
- **Toast:** bandeau encre, texte feuille, centré en bas, angles vifs, 3,2s.

## Do's and Don'ts

### Do:
- **Do** réserver le vert bouteille (#0f5c4a) à l'actif, au juste, au focus et au candidat à l'actif ; le bouton principal reste à l'encre.
- **Do** séparer par des filets : encre pour ouvrir un bloc ou un panneau, gris (#c9ccd1) pour séparer, doux (#e3e5e8) entre les lignes, double pour clore un total ou désigner l'actif.
- **Do** ouvrir chaque panneau du tableau de bord par un filet d'encre et un `.panel-head` (titre à gauche, renvoi à droite), sans fond ni cadre.
- **Do** garder la barre latérale en feuille grise (#f5f6f4), séparée par un filet, avec la page courante en fond feuille bordé d'un filet gris.
- **Do** aligner à droite et composer en chiffres tabulaires toute colonne de scores, avec la virgule décimale.
- **Do** écrire les écarts négatifs entre parenthèses en rouge de perte, les positifs avec un « + ».
- **Do** nommer la métrique et le jeu d'évaluation sous chaque score affiché.
- **Do** composer tout texte d'archive en Source Serif 4 à 68ch au plus.
- **Do** garder les angles vifs (0px) sur tout élément, y compris les onglets et les indicateurs.

### Don't:
- **Don't** construire de cartes de KPI encadrées ou ombrées, de pastilles arrondies ou de dégradés décoratifs : un panneau est un bloc à filet, un chiffre-clé vit dans une rangée de totaux.
- **Don't** ajouter d'ombre portée ou d'arrondi, même aux panneaux flottants.
- **Don't** utiliser le vert bouteille pour décorer, pour un lien ordinaire ou pour le fond d'un bouton.
- **Don't** ajouter un second mouvement de déplacement : les survols ne font que changer de couleur (150ms), seul le double filet glisse.
- **Don't** composer l'interface en serif ni le texte d'archive en grotesque.
