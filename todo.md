# Shadow

```cpp
#include <QPainter>
#include <QPen>
#include <QBrush>
#include <QColor>

void paintEvent(QPaintEvent *event) {
    QPainter painter(this);
    painter.setRenderHint(QPainter::Antialiasing);

    // 1. Define the shadow properties
    QColor shadowColor(0, 0, 0, 100); // Semi-transparent black
    QPoint shadowOffset(5, 5);       // X and Y offset
    qreal blurRadius = 10.0;         // Blur radius

    // 2. Draw the shadow shape
    // Translate the painter to the shadow's position
    painter.translate(shadowOffset);
    // Set a pen and brush for the shadow
    painter.setPen(Qt::NoPen);
    QBrush shadowBrush(shadowColor);
    painter.setBrush(shadowBrush);

    // Draw the blurred shadow shape (e.g., a circle)
    painter.drawEllipse(100, 100, 80, 80);

    // 3. Draw the main shape on top
    // Translate the painter back to the original position
    painter.translate(-shadowOffset);

    // Set a pen and brush for the main shape
    painter.setPen(QPen(Qt::black, 2));
    QBrush mainBrush(Qt::blue);
    painter.setBrush(mainBrush);

    // Draw the main shape
    painter.drawEllipse(100, 100, 80, 80);
}
```

# Revue de Wheel

Je commence par ce qui provoque de vrais bugs, puis les performances, la simplification, et enfin le style.

## 1. Bugs et erreurs probables (par ordre de gravité)

**Manipulation de widgets depuis le thread du clavier.** Le raccourci global est détecté dans le thread de la bibliothèque `keyboard`. Le signal est connecté à une lambda, donc `toggleWindowVisibility` (qui déplace, affiche et reconstruit les boutons) peut s'exécuter hors du thread Qt. C'est interdit et cause des plantages aléatoires, des avertissements « different thread » ou des affichages bizarres. Connecte le signal à une méthode d'un QObject vivant dans le thread principal, ou impose une connexion en file d'attente (`QueuedConnection`).

**Ombre coupée.** Le flou de 30 px (plus le décalage) dépasse la marge disponible : les boutons extérieurs sont à environ 20 px du bord de la fenêtre de 300 px. L'ombre est donc coupée en carré. Agrandis la fenêtre ou réduis le flou. Un `QGraphicsDropShadowEffect` sur toute la fenêtre translucide est aussi coûteux et parfois capricieux sous Windows. Dessine plutôt un disque de fond dans `paintEvent`.

**Gestion d'erreurs absente ou trop large.**

- `launch` fait un `Popen` sans `try/except` : une cible introuvable ou un chemin avec arguments fait planter le callback.
- `load_profiles` plante si une clé de profil manque ou si le JSON est mal formé. Prévois un profil de repli et une notification.
- `createBtn` avale toutes les exceptions avec un `print` sans traceback, ce qui rend le débogage pénible.

**Pipette (ColorPicker).**

- Le clic gauche est aussi transmis à l'application située sous le curseur, car pynput ne bloque pas l'événement. Tu cliques donc réellement sur un lien ou un bouton en choisissant la couleur. Deux pistes : bloquer uniquement les clics via le filtre d'événements Windows de pynput, ou utiliser un overlay plein écran quasi transparent qui capte le clic.
- `notifypy` est bloquant, et il attend une chaîne pour l'icône (tu lui passes un `Path`). Dans la roue, `QSystemTrayIcon.showMessage` fait la même chose sans dépendance. -> Convertion de path à str fait.

## 2. Performances

- **Reconstruction des boutons à chaque affichage.** Ne reconstruis que si le profil a changé depuis la dernière fois, ou pré-crée les boutons de chaque profil une fois pour toutes et affiche/masque.
- **Relecture du JSON à chaque ouverture.** Charge-le une fois et ne le relis que si la date de modification du fichier a changé. Tu gardes le rechargement à chaud sans le coût.
- **Rendu des SVG.** Tu recrées un pixmap 64×64 à chaque fois, puis tu le réduis à 32. L'icône est floue sur écran haute densité. Passe l'icône SVG directement à `QIcon` (rendu net à toute échelle) et mets les icônes en cache.
- **Feuille de style de la pipette.** Elle est réécrite et reparsée toutes les 30 ms. Ne la change que si la couleur a changé, ou mieux, dessine un rectangle et le texte dans `paintEvent`.
- **Démarrage de la pipette.** La lancer comme processus séparé coûte environ une seconde (nouvel interpréteur et import de Qt). Si ça te gêne, intègre-la au processus principal comme un widget qu'on affiche.

## 3. Simplification

- **Code mort à supprimer** :
  - `format_shortcut` (en plus, sans `self`)
  - `X_POSITIONS` / `Y_POSITIONS`, dont les valeurs ne servent à rien : `x` et `y` de `createBtn` sont ignorés
  - `buttonSizePx`
  - `borderButtons_pressed`
  - `toggle_requested` et la logique `active` dans la pipette
  - `hex_to_rgb`, `divide_list_in_chunks` si inutilisées
  - le `adjustSize()` après un `setFixedSize`
  - `ICONS_DIR` et `BASE_DIR` dupliqués dans `utility`
- **Signal du raccourci.** Il transporte une chaîne qui sert seulement à être comparée à elle-même. Un signal sans argument suffit.
- **`from X import *`.** Remplace par des imports explicites.
- **Données et comportement.** `load_profiles` mélange lecture JSON et création de callbacks, et duplique `icon` en `iconPath`. Fais lire le JSON tel quel et fabrique les callbacks au moment de créer les boutons.
- **Choix du profil.** Au lieu de la chaîne `if/elif` avec regex, mets un champ « motif » dans le JSON : ajouter une appli ne demande plus de toucher au code. Une simple recherche de sous-chaîne en minuscules suffit. Détecter le nom du processus plutôt que le titre de la fenêtre est plus fiable (une page web intitulée « Fusion » serait prise pour Fusion 360).
- **Table `ACTION_TYPES`.** Fais en sorte que chaque handler reçoive directement le dictionnaire d'action, et les lambdas disparaissent.
- **Boutons.** Garde `deleteLater` seul au lieu de `hide` + `setParent(None)` + `deleteLater`. Ne déplace pas la fenêtre quand tu la masques.
- **Pipette.** Tout est au niveau du module, avec des globales. Encapsule dans une classe et une fonction `main`.
- **Organisation.** Sépare au moins `main.py` en actions, profils et construction de l'app.
- **Si tu empaquettes en exécutable.** `Path(__file__)` ne pointe plus au bon endroit : prévois un chemin de base qui gère le mode « gelé ». Il faut aussi inclure les plugins Qt pour les SVG.
- **À la fermeture.** Appelle `trayIcon.hide()` et `unhook_all_hotkeys`, sinon une icône fantôme peut rester dans la barre. Idem pour « Reload » : vérifie que `restart_application` ne laisse pas les raccourcis enregistrés en double (je ne vois pas son code).

## 4. Amélioration du QSS

- **Sens du dégradé.** Le dégradé horizontal (gauche → droite) rend un côté du bouton lourd. Un dégradé diagonal, clair en haut à gauche et sombre en bas à droite, simule une source de lumière. Un dégradé radial avec point focal décalé donne un effet de bulle.
- **États.** Aujourd'hui, le `pressed` est plus clair que le normal : l'usage est l'inverse (enfoncé = plus sombre, avec un léger décalage du contenu d'un pixel). Le `hover` ne change que la première couleur. Fais varier les deux extrémités.
- **Bordure.** Une bordure blanche semi-transparente (`rgba`) fait plus « verre » qu'un gris plein.
- **Un seul sélecteur pour tous les boutons.** Différencie le bouton central (plus petit, plus discret, fond presque transparent) avec son nom d'objet. Tu peux aussi donner une couleur d'accent par profil via une propriété dynamique.
- **Fichier `.qss` séparé.** Garde la structure dans un fichier et injecte seulement les couleurs depuis la config. C'est plus lisible qu'une longue chaîne dans `main()`.
- **Limites à connaître.** Le QSS n'a ni transitions ni flou. Pour un survol animé, il faut une `QPropertyAnimation` côté code.

## 5. Couleurs et UX

Ton dégradé actuel (gris-bleu vers indigo profond) est un bon point de départ, mais l'indigo `#1E2892` très saturé est lourd sur fond variable. Trois directions :

1. **Indigo nocturne, ta base affinée.** Disque de fond `#14172B` semi-transparent, boutons `#3A4170` → `#232A6B`, bordure `#5B64A8` atténuée, survol et accent `#7C8CFF`, enfoncé `#1A1F52`, icônes `#E6E9FF`. Pour faire ressortir le bouton actif ou central, ajoute un accent chaud complémentaire comme l'ambre `#FFB454`.
2. **Ardoise et cyan**, dans l'esprit des outils de CAO : fond `#1B1F2A`, boutons `#2B3242` → `#1F2533`, accent `#4CC9F0`, texte `#E8ECF4`.
3. **Graphite et turquoise** : fond `#20242C`, accent `#2DD4BF`. Plus sobre.

Garde un contraste d'au moins 4,5:1 pour tout texte, et des icônes claires sur fond sombre.

Côté ergonomie :

- Les boutons n'ont que des icônes. Affiche le nom de l'action survolée au centre de la roue plutôt qu'en infobulle.
- Ferme la roue avec Échap, un clic à l'extérieur ou un clic droit.
- Si les boutons dépassent environ 8, ils se chevauchent : fais varier le rayon avec leur nombre, ou pagine (c'est sans doute à ça que servait `divide_list_in_chunks`).
- Idée plus ambitieuse : choisir l'action selon l'angle de la souris, avec des secteurs entiers cliquables plutôt que des petits cercles (plus rapide à viser, et ça permet les gestes de « flick »).
- Si tu passes la pipette en overlay plein écran, tu peux aussi définir un curseur en croix sur cette fenêtre, sans toucher au curseur système, ce qui répond à ton envie de changer l'apparence du curseur.

Si tu veux, je peux détailler l'une de ces pistes, par exemple la gestion du focus ou l'overlay de la pipette, qui sont les deux changements les plus structurants.
