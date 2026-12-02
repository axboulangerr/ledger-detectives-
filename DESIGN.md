---
name: Les Détectives du Grand Livre
description: Rapport des modèles imprimé comme le bilan d'une société anonyme, avec une feuille blanche, de l'encre, des filets et un seul accent pour l'actif.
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
    fontSize: "2rem"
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
  nav-link:
    textColor: "{colors.encre-2}"
    padding: "12px 0 10px"
  nav-link-active:
    textColor: "{colors.encre}"
---

# Design System: Les Détectives du Grand Livre

## Overview

**Creative North Star: "Le bilan imprimé de société anonyme"**

Le site se lit comme le rapport annuel d'une société anonyme du début du siècle, celle-là même dont les assemblées générales nourrissent les données. Chaque phase de la compétition est un poste du bilan, chaque modèle une ligne du registre, chaque score un chiffre aligné dans une colonne à filets. La structure tient entièrement à la typographie et aux filets : feuille blanche, encre presque noire, filets gris, et un seul vert bouteille réservé à ce qui est actif.

La densité est celle d'un document comptable, pas d'un tableau de bord : des tableaux pleine largeur, des colonnes chiffrées alignées à droite en chiffres tabulaires, des en-têtes de colonnes en petites capitales condensées. Le texte d'archive change de registre : il est composé en serif de texte, en galée, à 68 caractères par ligne, pour être lu et vérifié.

Le rejet confirmé par la direction est le tableau de bord à cartes de KPI, barre latérale et dégradés. Rien ne flotte, rien n'est arrondi, rien n'a d'ombre portée.

**Key Characteristics:**
- Feuille blanche, encre, filets ; un seul accent vert bouteille, réservé à l'actif.
- Filet simple entre les lignes ; double filet sous un total, sous l'en-tête du rapport et sous le modèle actif.
- Chiffres tabulaires partout où un nombre se compare à un autre.
- Une grotesque (Archivo) pour l'interface, une serif de texte (Source Serif 4) pour les passages d'archive.
- Angles vifs partout, aucune ombre, aucune carte.
- Un seul mouvement signifiant : le double filet qui glisse vers le nouveau modèle actif à la promotion.

## Colors

Une palette d'imprimerie : encre et papier, un vert bouteille pour l'actif, un rouge de perte pour ce qui est négatif ou destructif.

### Primary
- **Vert bouteille** (`vert-bouteille`) : la seule couleur d'accent. Elle marque l'actif et rien d'autre : le double filet sous le score officiel de chaque poste et sous la ligne du modèle actif, la mention « Actif », le point de statut quand l'API est connectée, les spans d'acteurs annotés, la diagonale d'une matrice de confusion, le verdict juste, l'anneau de focus et le curseur de saisie.
- **Lavis vert** (`vert-bouteille-lavis`) : le fond des spans d'acteurs dans la galée, de la diagonale des matrices et de la sélection de texte.

### Secondary
- **Rouge de perte** (`rouge-perte`) : couleur sémantique, pas un second accent. Elle signale un écart négatif à l'actif (écrit entre parenthèses comptables, « (0,303) »), l'action « Supprimer », le verdict faux, les spans prédits par le modèle (soulignement tireté) et les messages d'erreur.
- **Lavis rouge** (`rouge-perte-lavis`) : fond des alertes et survol du bouton de suppression.

### Neutral
- **Encre** (`encre`) : texte courant, titres, bouton principal, filets forts (haut des tableaux, haut du bilan, double filet de l'en-tête et des totaux), barres des distributions.
- **Encre seconde** (`encre-2`) : chapeaux, paramètres, en-têtes de colonnes, liens de navigation au repos.
- **Encre tierce** (`encre-3`) : métadonnées, notes de bas de poste, contexte autour du passage annoté, placeholders, barres secondaires.
- **Filet** (`filet`) : filets sous les en-têtes de tableau, séparation des postes, bordure des champs, score vide.
- **Filet doux** (`filet-doux`) : filet entre les lignes d'un tableau et entre les termes d'une liste de faits.
- **Feuille** (`feuille`) : le fond de toute la page.
- **Feuille grise** (`feuille-grise`) : survol et sélection d'une ligne, fond du panneau d'entraînement, des blocs de code et des boutons secondaires survolés.

### Named Rules
**The Seul-Actif Rule.** Le vert bouteille ne sert qu'à désigner ce qui est actif, juste ou focalisé. Un élément décoratif, un lien ordinaire ou un bouton d'action ne le prend jamais. Le bouton principal est à l'encre, pas au vert.

**The Parenthèses Rule.** Une perte s'écrit comme en comptabilité : entre parenthèses, en rouge de perte, sans signe moins. Un gain s'écrit avec un « + » explicite, à l'encre.

## Typography

**Display Font:** Archivo Variable (repli Archivo, ui-sans-serif, system-ui)
**Body Font:** Archivo Variable pour l'interface ; Source Serif 4 Variable (repli Georgia, Times New Roman) pour les passages d'archive
**Label/Mono Font:** Archivo en chasse condensée pour les libellés ; ui-monospace (SF Mono, Menlo) pour le code

**Character:** Une grotesque d'imprimerie dont on joue la chasse (élargie à 106-112 % pour les titres et le nom, condensée à 75-85 % pour les libellés) face à une serif de texte à taille optique pour les archives. Tous les nombres sont en chiffres alignés ; ceux qui se comparent sont tabulaires.

### Hierarchy
- **Display** (500, clamp(2.5rem, 4.6vw, 3.75rem), interligne 1, tabulaire) : le score officiel de chaque poste du bilan, doublement souligné en vert. Rien d'autre.
- **Figure** (500, 1.75 à 2rem, approche -0.02em, tabulaire) : les totaux des statistiques, le score principal d'une fiche de modèle, le verdict d'un essai.
- **Headline** (650, 2rem, 1.625rem sous 760px, interligne 1.1, chasse 106 %) : le titre de page (« Bilan des modèles », « Données annotées »).
- **Title** (650, 1.375rem, interligne 1.2, chasse 106 %) : les titres de section (« Registre des modèles », « Évaluation »).
- **Title-sm** (650, 1.0625rem, interligne 1.3) : intitulé d'un poste du bilan, titre d'un état vide.
- **Body** (400, 0.9375rem, interligne 1.5) : texte d'interface et cellules. Chapeaux limités à 70-72ch.
- **Galley** (400, 1.0625rem, interligne 1.68, max 68ch, césure automatique) : le passage d'archive, et lui seul.
- **Meta** (400, 0.8125rem) : notes sous les postes, dates, sous-titres de lignes, compteurs.
- **Label** (600, 0.75rem, approche 0.05em, chasse 75 %, capitales) : en-têtes de colonnes, libellés de champs, intitulés des totaux. Les titres de groupes du registre (« PHASE 1 · RELATION CAUSALE ») suivent la même voix à 0.8125rem, chasse 80 %, posés sur un filet d'encre.

### Named Rules
**The Deux-Registres Rule.** La serif est réservée au texte d'archive. L'interface, les chiffres et les titres sont en Archivo ; un passage de 1907 n'est jamais composé en grotesque.

**The Colonne-Chiffrée Rule.** Tout nombre qui se compare à un autre est en chiffres tabulaires et aligné à droite ; la virgule décimale française est conservée (« 0,719 »).

## Layout

Une seule colonne de rapport, centrée, plafonnée à 1320px, avec une gouttière latérale fluide (clamp(16px, 3vw, 32px)). En tête, un en-tête de rapport : nom et sous-titre de l'exercice à gauche, statut de l'API à droite, puis un double filet d'encre, puis le sommaire (navigation horizontale) posé sur un filet gris.

Le rythme vertical suit l'échelle de 4 à 64px (s1 à s8) : 48px entre sections, 32px pour la première, 16px entre un titre de section et son contenu. Le premier écran du bilan est une grille de trois postes égaux, séparés par des filets verticaux, entre un filet d'encre en haut et en bas ; dessous, le registre pleine largeur, groupé par phase.

Les pages de lecture (Données, Essai) passent à deux colonnes : liste à gauche, lecteur collant à droite (ratio 1.05/1 ou 1.2/1, espacement 32px). Les statistiques utilisent une grille auto-fit de colonnes d'au moins 380px.

Responsive : sous 960px, les doubles colonnes s'empilent et le lecteur cesse d'être collant. Sous 760px, les trois postes s'empilent avec des filets horizontaux, les totaux passent à deux colonnes, les colonnes Paramètres et Date du registre disparaissent et les actions descendent sous le nom du modèle, le sommaire défile horizontalement sans retour à la ligne.

## Elevation & Depth

Le système est plat. Aucune ombre portée, aucune superposition tonale : la profondeur est remplacée par la hiérarchie des filets. Un filet d'encre ouvre un bloc (haut d'un tableau, du bilan, du lecteur, d'un avis), un filet gris sépare, un filet doux sépare les lignes, un double filet clôt un total ou désigne l'actif. Les seuls éléments superposés (panneau de connexion à l'API, toast) sont posés à plat, bordés d'un filet d'encre, sans ombre.

### Named Rules
**The Filet-Pas-Ombre Rule.** On sépare par un filet, jamais par une ombre ou un fond de carte. Le soulignement des spans annotés utilise un trait intérieur de 2px, ce qui reste un filet, pas une élévation.

**The Double-Filet Rule.** Le double filet (4 à 5px, `double`) a deux sens et deux seulement. À l'encre, il clôt : sous l'en-tête du rapport, sous une rangée de totaux, sous un reçu d'essai. Au vert bouteille, il désigne l'actif : sous le score officiel d'un poste, sous le score principal d'une fiche, sous la ligne du modèle actif dans le registre.

## Shapes

Angles vifs sans exception (`rounded.none`) : boutons, champs, panneaux, barres, et même le point de statut de l'API, qui est un petit carré bordé. Les formes sont des rectangles et des traits : barres horizontales pleines de 10px de haut pour les distributions, filets pleins, doubles ou tiretés. Le tireté a un sens précis : la prédiction d'un modèle sur le texte (rouge de perte) ou une ligne en cours de chargement (gris).

## Components

### Buttons
Des boutons de composteur : rectangulaires, pleins, sans fioriture.
- **Shape:** angles vifs (0px), filet d'encre de 1px.
- **Primary:** fond encre, texte feuille, 600 à 0.875rem, padding 10px 14px. Un seul par zone : « Entraîner un modèle » en tête du registre, « Entraîner et évaluer », « Se connecter ».
- **Hover / Focus:** le fond s'éclaircit légèrement au survol, passe au noir à l'appui (transition de couleur 150ms) ; le focus clavier est un contour vert bouteille de 2px décalé de 2px.
- **Secondary:** fond feuille, texte encre, même filet ; survol en feuille grise.
- **Quiet:** sans fond ni bordure, texte encre seconde, 500, padding 6px 8px ; survol en feuille grise. C'est le bouton des actions de ligne (« Promouvoir ») et des annulations. Sa variante danger (« Supprimer ») est en rouge de perte, survol en lavis rouge.
- **Disabled:** fond filet doux, bordure filet, texte encre tierce.

### Inputs / Fields
- **Style:** fond feuille, filet gris de 1px avec le bord inférieur renforcé en encre tierce, comme une ligne de formulaire à remplir ; angles vifs ; padding 8px 10px.
- **Label:** au-dessus du champ, dans la voix Label (capitales condensées, encre seconde) ; aide en dessous en Meta.
- **Focus:** contour vert bouteille de 2px collé au champ, bordure vert bouteille.
- **Error:** message dans une alerte en lavis rouge sous le formulaire.

### Navigation
Le sommaire du rapport : liens horizontaux en encre seconde (500), espacés de 24px, sur un filet gris. Survol en encre ; page courante en encre avec un filet d'encre de 2px dessous. Sous 760px, il défile horizontalement.

### Registre (tableau à filets)
Le composant central. En-têtes de colonnes en Label sur un filet gris ; lignes séparées par un filet doux, padding 10px 12px, première et dernière colonnes collées aux marges ; colonnes chiffrées alignées à droite en tabulaire ; survol de ligne en feuille grise. Le modèle actif est en gras (nom et score) et porte la mention « Actif » en vert bouteille. Un pied de tableau « Total » s'ouvre sur un filet d'encre.

### Poste du bilan (signature)
Trois colonnes égales, une par phase : intitulé en Title-sm, nom du modèle actif en encre seconde, score officiel en Display souligné d'un double filet vert de 5px, puis une note en Meta qui nomme toujours la métrique et le jeu d'évaluation. Sans modèle, le score vide et son double filet passent en gris filet.

### Solde glissant (signature)
Le double filet vert de 4px qui marque la ligne active du registre est un seul trait positionné, pas une bordure de ligne. À la promotion, il glisse vers la nouvelle ligne active en 200ms (`cubic-bezier(0.16, 1, 0.3, 1)`). C'est le seul déplacement du site ; il est coupé quand l'utilisateur demande moins de mouvement.

### Galée (passage d'archive)
Texte en Source Serif 4, 68ch, césure automatique. Le contexte autour du passage annoté est en encre tierce, le passage en encre. Les spans d'acteurs annotés sont sur lavis vert avec un trait vert de 2px en pied ; les spans prédits sont soulignés d'un tireté rouge de perte de 2px. Une légende au-dessus reprend chaque marque en échantillon.

### Totaux et reçus
Rangées de chiffres entre un filet d'encre en haut et un double filet d'encre en bas : intitulés en Label, valeurs en Figure, cellules séparées par des filets gris verticaux. Le reçu d'un essai suit le même cadre.

### Avis et messages
- **Avis** (« L'API est nécessaire ») : entre un filet d'encre et un filet gris, 80ch au plus, bloc de code sur feuille grise avec un filet d'encre à gauche.
- **Toast:** bandeau encre, texte feuille, centré en bas, angles vifs, 3,2s.

## Do's and Don'ts

### Do:
- **Do** réserver le vert bouteille (#0f5c4a) à l'actif, au juste et au focus ; le bouton principal reste à l'encre.
- **Do** séparer par des filets : encre pour ouvrir un bloc, gris (#c9ccd1) pour séparer, doux (#e3e5e8) entre les lignes, double pour clore un total ou désigner l'actif.
- **Do** aligner à droite et composer en chiffres tabulaires toute colonne de scores, avec la virgule décimale.
- **Do** écrire les écarts négatifs entre parenthèses en rouge de perte, les positifs avec un « + ».
- **Do** nommer la métrique et le jeu d'évaluation sous chaque score affiché.
- **Do** composer tout texte d'archive en Source Serif 4 à 68ch au plus.
- **Do** garder les angles vifs (0px) sur tout élément, y compris les indicateurs.

### Don't:
- **Don't** construire de cartes de KPI, de barre latérale ou de dégradés : le registre est un tableau, le bilan une rangée de postes.
- **Don't** ajouter d'ombre portée ou d'arrondi, même aux panneaux flottants.
- **Don't** utiliser le vert bouteille pour décorer ou pour un lien ordinaire.
- **Don't** ajouter un second mouvement de déplacement : les survols ne font que changer de couleur (150ms), seul le double filet glisse.
- **Don't** composer l'interface en serif ni le texte d'archive en grotesque.
