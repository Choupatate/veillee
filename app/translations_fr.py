"""French interface strings (FEATURES.md F38).

Keys are the English source strings exactly as they appear in the
templates, so a missing entry falls back to readable English rather than a
raw key. `tests/test_i18n.py` walks the templates and fails if any string
passed to `_()` is missing here, so the fallback stays a safety net rather
than a habit.

Tone note: the app addresses the child directly in a few places ("before
you were born"), and French keeps that familiar register — "tu", never
"vous". The family writing the book is being spoken to, not a customer.
"""

TRANSLATIONS_FR = {
    # --- the app's own name (STORYBOOK_TITLE overrides this in either
    # language; this is only the default when no family title is set) -----
    "Veillée": "La Veillée",

    # --- navigation and chrome ---------------------------------------------
    "Skip to content": "Aller au contenu",
    "Switch light and dark. Hold, or press the down arrow, for theme "
    "options.":
        "Basculer clair / sombre. Maintenez appuyé, ou appuyez sur la "
        "flèche du bas, pour les options d'apparence.",
    "Hold for theme options": "Maintenez pour les options d'apparence",
    "Colour scheme": "Palette",
    "How it looks": "L'apparence",
    # --- making a theme (F50) ----------------------------------------------
    "Themes": "Apparences",
    "Yours": "Les vôtres",
    "None yet.": "Aucune pour l'instant.",
    "New theme": "Nouvelle apparence",
    "Came with the app": "Fournies avec l'application",
    "Can't be changed from here.": "Non modifiables ici.",
    "Use it": "L'utiliser",
    "Colours": "Couleurs",
    "Pictures": "Images",
    "Prompt": "Consigne",
    "Copy": "Copier",
    "Copied": "Copié",
    "Upload": "Envoyer",
    "Borrowed": "Empruntée",
    "Put the borrowed one back": "Remettre celle empruntée",
    "Change the description": "Modifier la description",
    "Describe the world": "Décrivez l'univers",
    "Colour schemes": "Palettes",
    "Delete this theme": "Supprimer cette apparence",
    "Delete this theme and all its pictures?":
        "Supprimer cette apparence et toutes ses images ?",
    "Picture for {name}": "Image pour {name}",
    "{drawn} of {total} pictures": "{drawn} images sur {total}",
    "A theme is how the book looks: its colours and its pictures. You can "
    "make your own — describe the world you want, and the app writes you a "
    "prompt for each of the book's pictures to paste into an image "
    "generator.":
        "Une apparence, c'est l'allure du livre : ses couleurs et ses "
        "images. Vous pouvez créer la vôtre — décrivez l'univers voulu, et "
        "l'application rédige pour chaque image du livre une consigne à "
        "coller dans un générateur d'images.",
    "A theme you make only needs its colours to work; every picture it "
    "hasn't got yet is borrowed from the one the app came with.":
        "Une apparence que vous créez n'a besoin que de ses couleurs pour "
        "fonctionner ; chaque image qui lui manque est empruntée à celle "
        "fournie avec l'application.",
    "This goes at the top of every picture prompt, so it is what keeps "
    "thirty-five separate drawings looking like one book.":
        "Ce texte ouvre chaque consigne : c'est lui qui fait que "
        "trente-cinq dessins séparés ressemblent à un seul livre.",
    # F52: the live preview above the colour fields.
    "Preview": "Aperçu",
    "Fill in the three colours to see them.":
        "Renseignez les trois couleurs pour les voir.",
    "Tick a colour scheme to see it.": "Cochez une palette pour la voir.",
    "The text colour is hard to read on that background ({ratio} to 1, "
    "where 4.5 is the usual floor). It saves either way — but try a "
    "lighter or darker text colour.":
        "La couleur du texte est difficile à lire sur ce fond ({ratio} "
        "contre 1, alors que 4,5 est le seuil habituel). L'enregistrement "
        "se fera quand même — mais essayez un texte plus clair ou plus "
        "sombre.",
    "3 years ago today": "Il y a 3 ans aujourd'hui",
    "FIRST WORD": "PREMIER MOT",
    "The night the power went out": "La nuit où le courant a été coupé",
    "Text": "Texte",
    "Accent colour": "Couleur d'accent",
    "Quiet text": "Texte discret",
    "Three colours each; the app works out the rest. Only tick the ones "
    "your world actually has — the reader's toggle offers exactly these.":
        "Trois couleurs par palette ; l'application déduit le reste. Ne "
        "cochez que celles qui existent dans votre univers — le bouton du "
        "lecteur propose exactement celles-là.",
    "Copy a prompt, paste it into an image generator in another window, "
    "then bring the picture back here. Ask for one picture at a time: the "
    "wording repeats the rules every time because a generator forgets them "
    "between images.":
        "Copiez une consigne, collez-la dans un générateur d'images dans "
        "une autre fenêtre, puis rapportez l'image ici. Demandez une image "
        "à la fois : la consigne répète les règles à chaque fois, car un "
        "générateur les oublie d'une image à l'autre.",
    "{drawn} of {total} pictures drawn. The rest are borrowed from the "
    "theme the app came with, so the book already works — fill these in "
    "whenever you like, in any order.":
        "{drawn} images dessinées sur {total}. Les autres sont empruntées "
        "à l'apparence fournie avec l'application : le livre fonctionne "
        "déjà — complétez-les quand vous voulez, dans l'ordre que vous "
        "voulez.",
    "e.g. A Japanese woodblock print world: indigo, rust and off-white "
    "paper, strong outlines, flat colour, soft mist.":
        "ex. Un univers d'estampes japonaises : indigo, rouille et papier "
        "écru, traits marqués, aplats de couleur, brume douce.",
    "Saved.": "Enregistré.",
    "Theme deleted.": "Apparence supprimée.",
    "That theme could not be deleted.":
        "Cette apparence n'a pas pu être supprimée.",
    "Choose a picture first.": "Choisissez d'abord une image.",
    "Make a theme": "Créer une apparence",
    # --- setting the book up (F51) -----------------------------------------
    "Settings": "Réglages",
    "e.g. Milo's book": "ex. Le livre de Milo",
    "Set up your book": "Configurez votre livre",
    "Four questions, none of them required, all of them changeable later. "
    "Nothing here is technical — the technical part is already done.":
        "Quatre questions, aucune obligatoire, toutes modifiables plus "
        "tard. Rien ici n'est technique — la partie technique est déjà "
        "faite.",
    "What is the book called?": "Comment s'appelle le livre ?",
    "Who is it for?": "Pour qui est-il ?",
    "Their first name": "Son prénom",
    "They become the first person in the book's cast, and the family tree "
    "is drawn around them.":
        "Cette personne devient la première du livre, et l'arbre "
        "généalogique se dessine autour d'elle.",
    "When were they born?": "Quand est-il ou elle né(e) ?",
    "Every story then shows how old they were on the day it happened. "
    "Leave it blank and no ages are shown at all.":
        "Chaque histoire indiquera alors son âge le jour où elle s'est "
        "passée. Laissez vide et aucun âge ne sera affiché.",
    "Who writes in it?": "Qui écrit dedans ?",
    "One name and colour per line. With more than one, each story says who "
    "wrote it, in their own colour. Leave it blank if only one person "
    "writes.":
        "Un nom et une couleur par ligne. À plusieurs, chaque histoire "
        "indique qui l'a écrite, dans sa couleur. Laissez vide si une "
        "seule personne écrit.",
    "One name and colour per line.": "Un nom et une couleur par ligne.",
    "Follow each reader's browser": "Suivre le navigateur de chaque lecteur",
    "Start writing": "Commencer à écrire",
    "Not now": "Pas maintenant",
    "Your book is ready. Write the first story.":
        "Votre livre est prêt. Écrivez la première histoire.",
    "Everything about the book itself. Changes apply straight away — "
    "nothing here needs a restart.":
        "Tout ce qui concerne le livre lui-même. Les changements "
        "s'appliquent aussitôt — rien ici ne demande un redémarrage.",
    "These are kept in settings.json in your stories folder, so they travel "
    "with your backup.":
        "Ils sont conservés dans settings.json, dans votre dossier "
        "d'histoires : ils voyagent donc avec votre sauvegarde.",
    "Name of the book": "Nom du livre",
    "Birth date": "Date de naissance",
    "Shows the child's age at each memory, and turns on the Growing up "
    "page.":
        "Affiche l'âge de l'enfant à chaque souvenir, et active la page "
        "« Il grandit ».",
    "The book is about": "Le livre parle de",
    "Nobody in particular": "Personne en particulier",
    "Family-tree words like “aunt” and “cousin” are worked out relative to "
    "this person.":
        "Les mots de parenté comme « tante » et « cousin » sont calculés "
        "par rapport à cette personne.",
    "Narrators": "Narrateurs",
    "The one the app came with": "Celle fournie avec l'application",
    "The book's own look. Each reader can still choose another for their "
    "own screen.":
        "L'allure du livre. Chaque lecteur peut toujours en choisir une "
        "autre pour son propre écran.",
    "Describe a way of drawing, not a place: what it is drawn with, how it "
    "is lit, what the lines are like. A world named as a setting — “a neon "
    "city at night”, “a misty forest” — makes a generator draw the setting "
    "instead of the thing being asked for. The colours are added for you.":
        "Décrivez une manière de dessiner, pas un lieu : avec quoi c'est "
        "dessiné, comment c'est éclairé, à quoi ressemblent les traits. Un "
        "univers nommé comme un décor — « une ville néon la nuit », « une "
        "forêt brumeuse » — pousse le générateur à dessiner le décor plutôt "
        "que ce qui est demandé. Les couleurs sont ajoutées pour vous.",
    "Do the first one, look at it, and only then do the rest.":
        "Faites la première, regardez-la, et seulement ensuite faites les "
        "autres.",
    "If it comes back as a scene rather than a single object, or in colours "
    "you didn't choose, the description is what to change — not the picture.":
        "Si elle revient sous forme de scène plutôt que d'objet seul, ou "
        "dans des couleurs que vous n'avez pas choisies, c'est la "
        "description qu'il faut changer — pas l'image.",
    "Light and dark": "Clair et sombre",
    "The half-moon button in the nav switches between them. Hold it down "
    "for the full set — including going back to whatever your phone or "
    "computer does on its own.":
        "Le bouton demi-lune de la barre de navigation bascule de l'un à "
        "l'autre. Maintenez-le appuyé pour tout le choix — y compris le "
        "retour au réglage de votre téléphone ou de votre ordinateur.",
    "Under that same hold: the book's whole look, pictures and all. It "
    "changes your screen only, not anyone else's.":
        "Sous ce même appui long : toute l'apparence du livre, images "
        "comprises. Cela ne change que votre écran, pas celui des autres.",
    "The flame button turns the slow flicker on the page on and off. It is "
    "off for good once you turn it off, on this screen.":
        "Le bouton flamme active ou désactive le lent vacillement de la "
        "page. Une fois désactivé, il le reste sur cet écran.",
    "Dark": "Sombre",
    "Light": "Clair",
    "Manuscript": "Manuscrit",
    "System": "Système",
    "Theme": "Thème",
    "Firelight": "Lueur du feu",
    "Language": "Langue",
    "People": "Personnes",
    "Help": "Aide",
    "Accounts": "Comptes",
    "Account": "Compte",
    "+ New story": "+ Nouvelle histoire",
    "+ Instant": "+ Instant",
    "Log out": "Se déconnecter",
    "Timeline": "Fil du temps",
    "Edit": "Modifier",
    "Save": "Enregistrer",
    "Cancel": "Annuler",
    "Delete": "Supprimer",
    "Restore": "Restaurer",
    "Import": "Importer",

    # --- login / accounts ---------------------------------------------------
    "Log in": "Se connecter",

    # --- claiming a fresh book (F60) ---------------------------------------
    "This copy": "Cette copie",
    "the version you are running, worth quoting if you ever ask for help. A copy built from source rather than installed from a published release reads \"dev\".":
    "la version que vous utilisez, à indiquer si vous demandez de l'aide un "
    "jour. Une copie construite depuis les sources plutôt qu'installée "
    "depuis une version publiée affiche « dev ».",
    "Claim this book": "Prendre possession du livre",
    "Nobody has claimed this book yet.":
    "Personne n'a encore pris possession de ce livre.",
    "The code is printed in this server's own logs — the same window or terminal you started it from.":
    "Le code s'affiche dans les journaux du serveur — la fenêtre ou le "
    "terminal depuis lequel vous l'avez démarré.",
    "Claim code": "Code d'installation",
    "Choose a password for the book": "Choisissez un mot de passe pour le livre",
    "At least 8 characters. Everyone who reads the book will use it.":
    "Au moins 8 caractères. Toute la famille s'en servira pour lire le livre.",
    "This book is yours. Now let's set it up.":
    "Ce livre est le vôtre. Configurons-le.",
    "That code is not right.": "Ce code n'est pas le bon.",
    "Choose a password of at least {n} character.":
    "Choisissez un mot de passe d'au moins {n} caractère.",
    "Choose a password of at least {n} characters.":
    "Choisissez un mot de passe d'au moins {n} caractères.",
    "Memories fade, what's written stays.":
    "Les souvenirs s'évaporent, les écrits restent.",
    "Share": "Partager",
    "Write a story for our book — this link is just for you.":
    "Écris une histoire pour notre livre — ce lien est pour toi.",
    "Come and read our family book — this link makes you an account.":
    "Viens lire notre livre de famille — ce lien te crée un compte.",
    "Username": "Nom d'utilisateur",
    "Password": "Mot de passe",
    "Incorrect password.": "Mot de passe incorrect.",
    "Incorrect username or password.": "Nom d'utilisateur ou mot de passe incorrect.",
    "Incorrect invite code.": "Code d'invitation incorrect.",
    "Don't have an account?": "Pas encore de compte ?",
    "Request one.": "En demander un.",
    "No accounts yet —": "Aucun compte pour l'instant —",
    "request the first one": "demandez le premier",
    "to get started.": "pour commencer.",
    "Request an account": "Demander un compte",
    "Request account": "Demander un compte",
    "Ask whoever set this up for the invite code.":
        "Demandez le code d'invitation à la personne qui a installé ce livre.",
    "Your name": "Votre nom",
    "Note (optional)": "Note (facultatif)",
    "e.g. Milo's godmother": "ex. la marraine de Milo",
    "Invite code": "Code d'invitation",
    "Back to log in": "Retour à la connexion",
    "You're the first account on this book — it's been created as admin.":
        "Vous êtes le premier compte de ce livre — il a été créé en tant "
        "qu'administrateur.",
    "Thanks — an admin will review your request soon.":
        "Merci — un administrateur examinera votre demande bientôt.",

    # --- invitations and open requests (F39) --------------------------------
    "Ask to join, and someone in the family will let you in.":
        "Demandez à nous rejoindre, et quelqu'un de la famille vous ouvrira.",
    "Invite code (optional)": "Code d'invitation (facultatif)",
    "Leave this empty if you weren't given one — an admin will review your "
    "request.":
        "Laissez vide si on ne vous en a pas donné — un administrateur "
        "examinera votre demande.",
    "There are too many requests waiting to be reviewed. Try again later.":
        "Trop de demandes attendent d'être examinées. Réessayez plus tard.",
    "+ Invite": "+ Inviter",
    "Invite someone": "Inviter quelqu'un",
    "Pick who this is for and send them the link. They choose their own "
    "username and password — you never have to handle either.":
        "Choisissez pour qui, puis envoyez-lui le lien. Elle choisira "
        "elle-même son nom d'utilisateur et son mot de passe — vous n'avez "
        "jamais à les manipuler.",
    "Expires after (days)": "Expire après (jours)",
    "Create invitation": "Créer l'invitation",
    "Invitations sent": "Invitations envoyées",
    "Withdraw": "Retirer",
    "expires {date}": "expire le {date}",
    "Choose your login": "Choisissez vos identifiants",
    "You've been invited as {name}. Choose a username and a password — "
    "nobody else will see them.":
        "Vous avez été invité·e en tant que {name}. Choisissez un nom "
        "d'utilisateur et un mot de passe — personne d'autre ne les verra.",
    "3-32 characters: lowercase letters, numbers, hyphens.":
        "3 à 32 caractères : minuscules, chiffres, tirets.",
    "Confirm password": "Confirmer le mot de passe",
    "Create my account": "Créer mon compte",
    "Your account is ready — log in with it below.":
        "Votre compte est prêt — connectez-vous avec ci-dessous.",
    "Invitation not valid": "Invitation non valable",
    "This invitation isn't valid anymore — it may have already been used, "
    "withdrawn, or expired. Ask whoever sent it to you for a new one.":
        "Cette invitation n'est plus valable — elle a peut-être déjà été "
        "utilisée, retirée, ou elle a expiré. Demandez-en une nouvelle à la "
        "personne qui vous l'a envoyée.",
    "{name} already has an account": "{name} a déjà un compte",
    "already in the book: {name}": "déjà dans le livre : {name}",
    "{name} is already in the book and can already log in — approving this "
    "would give the same person a second account.":
        "{name} est déjà dans le livre et peut déjà se connecter — approuver "
        "cette demande donnerait un deuxième compte à la même personne.",
    "{name} is already in the book. Bind this request to them rather than "
    "adding a second entry.":
        "{name} est déjà dans le livre. Rattachez cette demande à cette "
        "personne plutôt que d'en ajouter une deuxième.",

    # --- audience groups (F40) ----------------------------------------------
    "Groups": "Cercles",
    "New group": "Nouveau cercle",
    "Create group": "Créer le cercle",
    "Save group": "Enregistrer le cercle",
    "No groups yet.": "Aucun cercle pour l'instant.",
    "e.g. Just us": "ex. Rien que nous",
    "nobody yet": "personne pour l'instant",
    "Who's in it": "Qui en fait partie",
    "can't log in yet": "ne peut pas encore se connecter",
    "A group is a handful of people a story can be kept to. Stories with no "
    "group are for everyone — that stays the default.":
        "Un cercle, c'est une poignée de personnes à qui une histoire peut "
        "être réservée. Les histoires sans cercle sont pour tout le monde — "
        "et ça reste le cas par défaut.",
    "Taking someone out means they stop seeing those stories straight away.":
        "Retirer quelqu'un lui retire l'accès à ces histoires "
        "immédiatement.",
    "{n} story": "{n} histoire",
    "{n} stories": "{n} histoires",
    "{n} story is kept to this group.": "{n} histoire est réservée à ce cercle.",
    "{n} stories are kept to this group.":
        "{n} histoires sont réservées à ce cercle.",

    # --- groups anyone can make (F41) ---------------------------------------
    "View": "Voir",
    "made by {name}": "créé par {name}",
    "{name} made this one.": "C'est {name} qui l'a créé.",
    "Anyone can make one, and the people in a group are the ones who can "
    "change it.":
        "Tout le monde peut en créer un, et ce sont les personnes qui en font "
        "partie qui peuvent le modifier.",
    "Name it first, then pick who's in it on the next screen. You'll be in it "
    "yourself.":
        "Donnez-lui d'abord un nom, puis choisissez qui en fait partie à "
        "l'écran suivant. Vous en ferez partie vous-même.",
    "A group is changed by the people in it, or by an admin.":
        "Un cercle se modifie par les personnes qui en font partie, ou par "
        "un administrateur.",
    "A group is changed by the people in it, so if you take yourself out you "
    "won't be able to change it again.":
        "Un cercle se modifie par les personnes qui en font partie : si vous "
        "vous retirez, vous ne pourrez plus le modifier.",
    "{n} of them was written by someone else. Adding a person here opens "
    "their writing too, not only yours.":
        "{n} d'entre elles a été écrite par quelqu'un d'autre. Ajouter une "
        "personne ici ouvre aussi ses écrits, pas seulement les vôtres.",
    "{n} of them were written by someone else. Adding a person here opens "
    "their writing too, not only yours.":
        "{n} d'entre elles ont été écrites par quelqu'un d'autre. Ajouter une "
        "personne ici ouvre aussi ses écrits, pas seulement les vôtres.",
    "This book is holding as many groups as it keeps. Rename or reuse one "
    "instead of adding another.":
        "Ce livre contient déjà autant de cercles qu'il en garde. Renommez ou "
        "réutilisez-en un plutôt que d'en ajouter un autre.",
    # Flash messages raised as groups.GroupError — the template stays the
    # catalog key and its values arrive separately, so these match.
    "Give the group a name.": "Donnez un nom au cercle.",
    "There is already a group called {name}.":
        "Il existe déjà un cercle appelé {name}.",
    "Unknown person: {person}.": "Personne inconnue : {person}.",
    "{other} already covers exactly these people. Use that group, or choose "
    "a different set of people for this one.":
        "{other} regroupe déjà exactement ces personnes. Utilisez ce cercle, "
        "ou choisissez d'autres personnes pour celui-ci.",
    "There are already {n} groups, which is as many as this book keeps. "
    "Rename or reuse one instead.":
        "Il y a déjà {n} cercles, soit autant que ce livre en garde. Renommez "
        "ou réutilisez-en un.",

    "Who can see this": "Qui peut la voir",
    "Only {names}": "Seulement {names}",
    "Kept to {names}": "Réservée à {names}",
    "kept to a group": "réservée à un cercle",
    "Stories and people come back; logins never do. Accounts, invitations "
    "and write links stay where they were made, so restoring a zip can't "
    "quietly let someone else's family in.":
        "Les histoires et les personnes reviennent ; jamais les identifiants. "
        "Les comptes, les invitations et les liens d'écriture restent là où "
        "ils ont été créés : restaurer une sauvegarde ne peut donc pas faire "
        "entrer discrètement la famille de quelqu'un d'autre.",
    "Note: some stories are kept to groups you're not in, so a backup you "
    "download leaves them out. A complete backup has to come from someone "
    "who can see every story.":
        "À noter : certaines histoires sont réservées à des cercles dont "
        "vous ne faites pas partie, donc une sauvegarde téléchargée par vous "
        "les laissera de côté. Une sauvegarde complète doit venir de "
        "quelqu'un qui voit toutes les histoires.",
    "Change password": "Changer le mot de passe",
    "Current password": "Mot de passe actuel",
    "New password": "Nouveau mot de passe",
    "Confirm new password": "Confirmer le nouveau mot de passe",
    "Your password has been changed. Any other device you're logged in on "
    "will need to log in again.":
        "Votre mot de passe a été changé. Tout autre appareil connecté devra "
        "se reconnecter.",
    "Write links": "Liens d'écriture",
    "Create link": "Créer un lien",
    "Label (optional)": "Intitulé (facultatif)",
    "e.g. for the recital story": "ex. pour l'histoire du spectacle",
    "Expires after (days, optional)": "Expire après (jours, facultatif)",
    "Never": "Jamais",
    "Copy this now — it won't be shown again:":
        "Copiez-le maintenant — il ne sera plus affiché :",
    "Revoke": "Révoquer",
    "History": "Historique",
    "New account": "Nouveau compte",
    "+ New account": "+ Nouveau compte",
    "Create account": "Créer le compte",
    "Role": "Rôle",
    "No accounts yet.": "Aucun compte pour l'instant.",
    "Pending requests": "Demandes en attente",
    "Review": "Examiner",
    "Review request": "Examiner la demande",
    "Approve": "Approuver",
    "Reject request": "Rejeter la demande",
    "Reset password": "Réinitialiser le mot de passe",
    "Active write-links": "Liens d'écriture actifs",
    "Link": "Lier",
    "Set": "Définir",
    "Family member": "Membre de la famille",
    "— Create a new person —": "— Créer une nouvelle personne —",
    "Name, if creating a new person": "Nom, si vous créez une personne",

    # --- timeline -----------------------------------------------------------
    "No stories yet — this is where your family's memories will live.":
        "Aucune histoire pour l'instant — c'est ici que vivront les "
        "souvenirs de votre famille.",
    "{n} year ago today —": "il y a {n} an aujourd'hui —",
    "{n} years ago today —": "il y a {n} ans aujourd'hui —",
    "turns {n} today": "a {n} ans aujourd'hui",
    "wedding anniversary": "anniversaire de mariage",
    "PACS anniversary": "anniversaire de PACS",
    "anniversary": "anniversaire",
    "{n}-year {kind} today": "{n} ans de {kind} aujourd'hui",
    "Nothing new in {n} month —": "Rien de neuf depuis {n} mois —",
    "Nothing new in {n} months —": "Rien de neuf depuis {n} mois —",
    "a little story?": "une petite histoire ?",
    "{n} month of writing has never been backed up —":
    "{n} mois d'écriture n'a jamais été sauvegardé —",
    "{n} months of writing have never been backed up —":
    "{n} mois d'écriture n'ont jamais été sauvegardés —",
    "keep a copy somewhere safe.": "gardez-en une copie en lieu sûr.",
    "Drafts ({n})": "Brouillons ({n})",
    "Archived ({n})": "Archivées ({n})",
    "Search titles, tags, people…": "Rechercher titres, mots-clés, personnes…",
    "Search stories by title, tag, or person":
        "Rechercher une histoire par titre, mot-clé ou personne",
    "Jump to the latest ↓": "Aller à la plus récente ↓",
    "No stories match": "Aucune histoire ne correspond à",
    "Jump to year": "Aller à l'année",
    "A sealed letter · opens {date}": "Une lettre scellée · s'ouvre le {date}",
    "Firsts": "Premières fois",
    "Growing up": "Grandir",
    "Open a page at random": "Ouvrir une page au hasard",
    "Read as a book": "Lire comme un livre",
    "Download as PDF": "Télécharger en PDF",
    "Download as EPUB": "Télécharger en EPUB",
    "Download everything (.zip)": "Tout télécharger (.zip)",
    "Import a backup": "Importer une sauvegarde",

    # --- story --------------------------------------------------------------
    "DRAFT": "BROUILLON",
    "ARCHIVED": "ARCHIVÉE",
    "Listen": "Écouter",
    "Transcript": "Transcription",
    "Story navigation": "Navigation entre les histoires",
    "At random": "Au hasard",
    "A sealed letter": "Une lettre scellée",
    "A sealed letter from {author}": "Une lettre scellée de {author}",
    "It opens on {date}.": "Elle s'ouvre le {date}.",

    # --- an evening, reading the book together (F64) ------------------------
    "Read together tonight": "Lire ensemble ce soir",
    "Tonight, by the fire": "Ce soir, au coin du feu",
    "{n} page for tonight.": "{n} page pour ce soir.",
    "{n} pages for tonight.": "{n} pages pour ce soir.",
    "Gather round: one reads aloud, the others listen.":
        "Approchez-vous : l'un lit à voix haute, les autres écoutent.",
    "Open the book": "Ouvrir le livre",
    "Another evening": "Une autre veillée",
    "{n} year ago today": "Il y a {n} an aujourd'hui",
    "{n} years ago today": "Il y a {n} ans aujourd'hui",
    "A sealed letter, opened on {date}": "Une lettre scellée, ouverte le {date}",
    "Page {n} of {total}": "Page {n} sur {total}",
    "Full screen": "Plein écran",
    "Turning the pages": "Tourner les pages",
    "Previous page": "Page précédente",
    "Next page": "Page suivante",
    "Tonight's pages": "Les pages de ce soir",
    "Close the book": "Refermer le livre",
    "Goodnight": "Bonne nuit",
    "The fire is low and the book is closed. Everything in it will still be "
    "here next time.":
        "Le feu baisse et le livre est refermé. Tout ce qu'il contient sera "
        "encore là la prochaine fois.",
    "Nothing to read together yet": "Rien à lire ensemble pour l'instant",
    "Once the book has a story or two, this is where an evening begins.":
        "Quand le livre aura une histoire ou deux, c'est ici que commencera "
        "la veillée.",

    # --- drafts / archived --------------------------------------------------
    "Drafts": "Brouillons",
    "No drafts right now.": "Aucun brouillon pour l'instant.",
    "Archived": "Archivées",
    "Nothing archived right now.": "Rien d'archivé pour l'instant.",

    # --- people / tree ------------------------------------------------------
    "New person": "Nouvelle personne",
    "+ New person": "+ Nouvelle personne",
    "Edit person": "Modifier la personne",
    "Family tree": "Arbre généalogique",
    "Almanac": "Almanach",
    "The people who show up again and again — grandparents, godparents, the "
    "family dog — get a page of their own here.":
        "Les personnes qui reviennent encore et encore — grands-parents, "
        "parrains et marraines, le chien de la famille — ont leur page ici.",
    "Friend of": "Ami de",
    "Born {date}": "Né le {date}",
    "Died {date}": "Mort le {date}",
    "Parents": "Parents",
    "Partner": "Conjoint",
    "Partners": "Conjoints",
    "Children": "Enfants",
    "Siblings": "Frères et sœurs",
    "Unions": "Unions",
    "Wedding": "Mariage",
    "PACS": "PACS",
    "Union": "Union",
    "wedding": "mariage",
    "union": "union",
    "Appears in": "Apparaît dans",
    "Link two people in the person editor and the tree will grow here.":
        "Reliez deux personnes dans l'éditeur et l'arbre poussera ici.",
    "Family tree views": "Vues de l'arbre",
    "Friends & others": "Amis et autres",
    "friend of": "ami de",
    "Other family": "Autre famille",

    # --- firsts / growth / almanac -----------------------------------------
    'Give any story a milestone label in the editor — "First steps", '
    '"First word" — and it\'ll appear here, in the order it happened.':
        "Donnez à une histoire un intitulé de première fois dans l'éditeur — "
        "« Premiers pas », « Premier mot » — et elle apparaîtra ici, dans "
        "l'ordre où c'est arrivé.",
    "Set {var} in your configuration to turn this on — the photo closest to "
    "each birthday, one per year.":
        "Définissez {var} dans votre configuration pour activer ceci — la "
        "photo la plus proche de chaque anniversaire, une par an.",
    "Add a cover photo to a story and it'll take its place here — the photo "
    "nearest each birthday, one per year, watching them grow in one glance.":
        "Ajoutez une photo de couverture à une histoire et elle prendra sa "
        "place ici — la photo la plus proche de chaque anniversaire, une par "
        "an, pour les voir grandir d'un seul coup d'œil.",
    "Newborn": "Nouveau-né",
    "Turning {n}": "{n} ans",
    "Add a birth, death, wedding, or PACS date to someone in the person "
    "editor, and it'll take its place here — a family's dates, month by "
    "month, the way a real record book keeps them.":
        "Ajoutez une date de naissance, de décès, de mariage ou de PACS à "
        "quelqu'un dans l'éditeur, et elle prendra sa place ici — les dates "
        "d'une famille, mois par mois, comme dans un vrai livre de famille.",
    "born, {year}": "né, {year}",
    "died, {year}": "mort, {year}",

    # --- book ---------------------------------------------------------------
    "Stories from {year}": "Histoires de {year}",
    "Stories from {start} to {end}": "Histoires de {start} à {end}",
    "Print / save as PDF": "Imprimer / enregistrer en PDF",

    # --- editor -------------------------------------------------------------
    "New story": "Nouvelle histoire",
    "Edit story": "Modifier l'histoire",
    "New instant": "Nouvel instant",
    "Untitled": "Sans titre",
    "Seal until": "Sceller jusqu'au",
    "Tags, comma separated": "Mots-clés, séparés par des virgules",
    "A first? (e.g. First steps)": "Une première fois ? (ex. Premiers pas)",
    "Who's in this story": "Qui est dans cette histoire",
    "Search names…": "Rechercher un nom…",
    "Search {label}": "Rechercher {label}",
    "Draft": "Brouillon",
    "Archive": "Archiver",
    "Another idea": "Une autre idée",
    "Sources": "Sources",
    "+ Add source": "+ Ajouter une source",
    "Photo": "Photo",
    "Take a photo": "Prendre une photo",
    "Add a photo": "Ajouter une photo",
    "Change photo": "Changer la photo",
    "No photo yet": "Pas encore de photo",
    "Voice": "Voix",
    "Record": "Enregistrer",
    "Pause": "Pause",
    "Stop": "Arrêter",
    "View history": "Voir l'historique",
    "You have an unsaved draft from": "Vous avez un brouillon non enregistré du",
    "Restore it": "Le restaurer",
    "Discard": "Abandonner",
    "One line…": "Une ligne…",
    "Name": "Nom",
    "Relation (e.g. your grandmother)": "Lien (ex. ta grand-mère)",
    "Born": "Naissance",
    "Died": "Décès",
    "Byline color": "Couleur de signature",
    "Zoom": "Zoom",
    "Zoom in": "Zoomer",
    "Zoom out": "Dézoomer",
    "Drag the photo to reposition it.":
        "Faites glisser la photo pour la repositionner.",
    "Use this photo": "Utiliser cette photo",
    "Sepia tone": "Teinte sépia",
    "Family": "Famille",
    "Parents (up to two)": "Parents (deux au maximum)",
    "+ Add union": "+ Ajouter une union",
    "Gender": "Genre",
    "Unset": "Non défini",
    "Add another person and you'll be able to link parents, a partner, and "
    "gender here — those pickers need someone else to point at.":
        "Ajoutez une autre personne et vous pourrez relier parents, conjoint "
        "et genre ici — ces sélecteurs ont besoin de quelqu'un d'autre.",

    # --- history ------------------------------------------------------------
    "Back to editor": "Retour à l'éditeur",
    "History for “{title}”": "Historique de « {title} »",
    "No earlier versions yet — every future save will be recorded here.":
        "Aucune version antérieure — chaque enregistrement futur sera noté ici.",

    # --- import -------------------------------------------------------------
    'Restore stories from a zip downloaded via "Download everything (.zip)". '
    "This only works if none of the zip's stories already exist here — if "
    "anything would collide, nothing is changed and you'll see an error below.":
        "Restaurez des histoires depuis un zip téléchargé via « Tout "
        "télécharger (.zip) ». Cela ne fonctionne que si aucune des histoires "
        "du zip n'existe déjà ici — en cas de conflit, rien n'est modifié et "
        "une erreur s'affiche ci-dessous.",
    "Choose a backup .zip": "Choisir un fichier .zip",

    # --- write links / delegate --------------------------------------------
    "Write for {name}": "Écrire pour {name}",
    "Your story is added straight to their book. You won't see anything else "
    "here, and this page won't show it back to you afterward.":
        "Votre histoire est ajoutée directement à leur livre. Vous ne verrez "
        "rien d'autre ici, et cette page ne vous la remontrera pas ensuite.",
    "Title": "Titre",
    "Date": "Date",
    "Story": "Histoire",
    "Add this story": "Ajouter cette histoire",
    "Thank you": "Merci",
    "Your story for {name} has been added to the book.":
        "Votre histoire pour {name} a été ajoutée au livre.",
    "Link not valid": "Lien non valide",
    "This link isn't valid anymore — it may have already been used, revoked, "
    "or expired. Ask whoever sent it to you for a new one.":
        "Ce lien n'est plus valide — il a peut-être déjà été utilisé, révoqué "
        "ou expiré. Demandez-en un nouveau à la personne qui vous l'a envoyé.",

    # --- errors -------------------------------------------------------------
    "Not found": "Introuvable",
    "That page doesn't exist, or it never did.":
        "Cette page n'existe pas, ou n'a jamais existé.",
    "Back to the timeline": "Retour au fil du temps",
    "That page had gone stale": "Cette page n'était plus à jour",
    "For safety this app refuses a form it can't match to your current "
    "session. Log in again and redo that last step — nothing was saved or "
    "lost.":
        "Par sécurité, cette application refuse un formulaire qu'elle ne peut "
        "pas rattacher à votre session. Reconnectez-vous et refaites cette "
        "dernière étape — rien n'a été enregistré ni perdu.",
    "This usually means the reverse proxy in front of this app isn't "
    "forwarding the address you typed. Whoever set it up should check that it "
    "sends X-Forwarded-Host and X-Forwarded-Proto, and that "
    "STORYBOOK_TRUSTED_PROXIES is set.":
        "Cela signifie en général que le proxy inverse placé devant cette "
        "application ne transmet pas l'adresse que vous avez saisie. La "
        "personne qui l'a configuré doit vérifier qu'il envoie "
        "X-Forwarded-Host et X-Forwarded-Proto, et que "
        "STORYBOOK_TRUSTED_PROXIES est défini.",
    "That file is too big": "Ce fichier est trop volumineux",
    "The upload limit is 128 MB. Try a smaller file, or copy it straight into "
    "the stories folder instead.":
        "La limite d'envoi est de 128 Mo. Essayez un fichier plus petit, ou "
        "copiez-le directement dans le dossier des histoires.",
    "File too large (max 128 MB).": "Fichier trop volumineux (128 Mo maximum).",
    "Your session expired. Reload the page and try again.":
        "Votre session a expiré. Rechargez la page et réessayez.",
    "Something was wrong with that request": "Cette requête posait problème",
    "The app couldn't make sense of what the browser sent. Reload the page "
    "and try again.":
        "L'application n'a pas compris ce que le navigateur a envoyé. "
        "Rechargez la page et réessayez.",
    "Not allowed": "Non autorisé",
    "You don't have access to that.": "Vous n'avez pas accès à cela.",
    "Too many attempts": "Trop de tentatives",
    "Wait a few minutes and try again.":
        "Attendez quelques minutes et réessayez.",
    "Too many attempts. Try again in about {n} minute.":
        "Trop de tentatives. Réessayez dans environ {n} minute.",
    "Too many attempts. Try again in about {n} minutes.":
        "Trop de tentatives. Réessayez dans environ {n} minutes.",
    "Something went wrong": "Quelque chose s'est mal passé",
    "That's a fault in the app, not anything you did. Your stories are files "
    "on disk and are unaffected.":
        "C'est un défaut de l'application, pas quelque chose que vous avez "
        "fait. Vos histoires sont des fichiers sur le disque et ne sont pas "
        "touchées.",
    "Not found.": "Introuvable.",

    # --- ages (F3) ----------------------------------------------------------
    "before you were born": "avant ta naissance",
    "{n} day old": "{n} jour",
    "{n} days old": "{n} jours",
    "{n} month old": "{n} mois",
    "{n} months old": "{n} mois",
    "{n} year old": "{n} an",
    "{n} years old": "{n} ans",

    # --- help page (F42) ----------------------------------------------------
    # The page is a glossary: one term, one line. Terms already translated
    # elsewhere (Story, Draft, Archived, Firsts, Growing up, History...) are
    # not repeated here — they resolve through their existing entry.
    "What each word here means, in one line each. Nothing is required "
    "reading, and nothing can be lost by accident: every save keeps the one "
    "before it.":
        "Ce que veut dire chaque mot d'ici, une ligne chacun. Rien n'est "
        "obligatoire à lire, et rien ne peut être perdu par accident : chaque "
        "enregistrement garde le précédent.",

    "Instant": "Instant",
    "A dated entry — a title, the day it happened, and as much writing and as "
    "many photos as you like.":
        "Une entrée datée — un titre, le jour où c'est arrivé, et autant de "
        "texte et de photos que vous voulez.",
    "A photo and one line, for a moment that doesn't need a whole story.":
        "Une photo et une ligne, pour un moment qui n'a pas besoin de toute "
        "une histoire.",
    "Unfinished. Only the people who write in this book can see it.":
        "Pas terminée. Seules les personnes qui écrivent dans ce livre la "
        "voient.",
    "Sealed letter": "Lettre scellée",
    "Hidden from the timeline — from you too — until the date you set.":
        "Cachée du fil du temps — de vous aussi — jusqu'à la date que vous "
        "avez choisie.",
    "Milestone": "Première fois",
    "A short label marking a real first (first steps, first word). It joins "
    "the Firsts page.":
        "Un court intitulé pour une vraie première fois (premiers pas, premier "
        "mot). Elle rejoint la page Premières fois.",
    "Put aside without deleting: off the timeline, still there on the "
    "Archived page.":
        "Mise de côté sans être supprimée : hors du fil du temps, toujours là "
        "sur la page Archivées.",
    "Facing a blank page? A new story opens with an idea to start from — ask "
    "for another until one fits.":
        "Devant la page blanche ? Une nouvelle histoire s'ouvre avec une idée "
        "pour démarrer — demandez-en une autre jusqu'à ce qu'une vous aille.",

    "Who can read a story": "Qui peut lire une histoire",
    "Every story is for the whole family, unless you keep it to a group.":
        "Chaque histoire est pour toute la famille, sauf si vous la réservez à "
        "un cercle.",
    "Group": "Cercle",
    "A named handful of people. Pick one in the editor and only those people "
    "— and you, always — can read that story.":
        "Une poignée de personnes, sous un nom. Choisissez-en un dans "
        "l'éditeur et seules ces personnes — et vous, toujours — pourront lire "
        "cette histoire.",
    "Making one": "En créer un",
    "Anyone can, from Groups in the nav. It puts you in the group, and the "
    "people in a group are the ones who can change it.":
        "Tout le monde peut le faire, depuis Cercles dans la navigation. Cela "
        "vous met dans le cercle, et ce sont les personnes qui en font partie "
        "qui peuvent le modifier.",
    "Widening one": "En élargir un",
    "Adding someone opens every story kept to that group, including other "
    "people's — the page tells you how many.":
        "Ajouter quelqu'un ouvre toutes les histoires réservées à ce cercle, y "
        "compris celles des autres — la page vous dit combien.",

    "Person": "Personne",
    "Family and friends you can tag in a story, each with a page listing the "
    "stories they appear in.":
        "La famille et les amis que vous pouvez marquer dans une histoire, "
        "chacun avec une page qui liste celles où ils apparaissent.",
    "Link parents and partners and it works the relationships out on its own "
    "— you never type a kinship word like great-aunt yourself.":
        "Reliez parents et conjoints et il déduit tout seul les liens — vous "
        "n'écrivez jamais un mot de parenté comme « grand-tante » vous-même.",
    "Life dates": "Dates de la vie",
    "A birthday, a wedding or PACS, a death. They surface on the timeline on "
    "the day, and fill the Almanac month by month.":
        "Un anniversaire, un mariage ou un PACS, un décès. Ils remontent sur "
        "le fil du temps le jour venu, et remplissent l'Almanach mois par "
        "mois.",

    "Everything in order, newest first, with what happened on this day in an "
    "earlier year when there's a match.":
        "Tout dans l'ordre, le plus récent en haut, avec ce qui s'est passé ce "
        "jour-là une année plus tôt quand il y a une correspondance.",
    "One page from the past, unannounced.":
        "Une page du passé, sans prévenir.",
    "Evening": "Veillée",
    "A handful of pages to read aloud together, one story to a screen: what "
    "happened on this day, a letter that has just opened, a few more at "
    "random. Every screen that opens it on the same day gets the same "
    "evening; “Another evening” deals a different one.":
        "Quelques pages à lire ensemble à voix haute, une histoire par "
        "écran : ce qui s'est passé ce jour-là, une lettre tout juste "
        "ouverte, quelques autres au hasard. Le même jour, chaque écran qui "
        "l'ouvre trouve la même veillée ; « Une autre veillée » en propose "
        "une autre.",
    "Every milestone, in the order it happened.":
        "Toutes les premières fois, dans l'ordre où elles sont arrivées.",
    "The story photo nearest each birthday, year beside year (needs the "
    "child's birth date set).":
        "La photo la plus proche de chaque anniversaire, année après année "
        "(demande que la date de naissance de l'enfant soit renseignée).",
    "Book and EPUB": "Livre et EPUB",
    "The whole book as flowing pages — to print, to save as a PDF, or to read "
    "on an e-reader.":
        "Tout le livre en pages continues — à imprimer, à enregistrer en PDF, "
        "ou à lire sur une liseuse.",

    "Photos and voice memos": "Photos et mémos vocaux",
    "Anywhere a photo can go, add one from your files or take it there and "
    "then. Any story can also carry a short recording — a child's own voice, "
    "or someone telling the story out loud.":
        "Partout où une photo peut aller, ajoutez-en une depuis vos fichiers "
        "ou prenez-la sur le moment. Chaque histoire peut aussi porter un "
        "court enregistrement — la voix de l'enfant, ou quelqu'un qui raconte "
        "à voix haute.",
    "The camera and the recorder need a secure connection (https). If those "
    "buttons aren't there, that's why — ask whoever set this up.":
        "L'appareil photo et l'enregistreur demandent une connexion sécurisée "
        "(https). Si ces boutons ne sont pas là, c'est pour cette raison — "
        "demandez à la personne qui a installé ce livre.",

    "Your account": "Votre compte",
    "Your own name and password rather than a shared one. Change it from "
    "Account in the nav.":
        "Votre propre nom et votre propre mot de passe, plutôt qu'un mot de "
        "passe partagé. Changez-le depuis Compte dans la navigation.",
    "Write link": "Lien d'écriture",
    "A one-off link letting someone add a single story without an account of "
    "their own.":
        "Un lien à usage unique qui laisse quelqu'un ajouter une seule "
        "histoire sans avoir de compte.",
    "Invitation": "Invitation",
    "How someone new gets in: an invite code from an admin, or a request an "
    "admin approves.":
        "Comment une nouvelle personne entre : un code d'invitation donné par "
        "un administrateur, ou une demande qu'un administrateur accepte.",

    "Every save keeps the previous version; a story's History page puts an "
    "older one back.":
        "Chaque enregistrement garde la version précédente ; la page "
        "Historique d'une histoire en remet une ancienne.",
    "Backup": "Sauvegarde",
    "Download everything (.zip) from the timeline's footer; Import a backup "
    "restores it.":
        "Tout télécharger (.zip) depuis le pied du fil du temps ; Importer une "
        "sauvegarde la restaure.",
    "The files themselves": "Les fichiers eux-mêmes",
    "Plain text and photos in folders — readable with or without this app, on "
    "any computer.":
        "Du texte simple et des photos dans des dossiers — lisibles avec ou "
        "sans cette application, sur n'importe quel ordinateur.",

    # Validation messages raised as plain strings by accounts.py/people.py
    # and translated at the one place they're shown (the flash call).
    "Passwords don't match.": "Les mots de passe ne correspondent pas.",
    "New passwords don't match.":
        "Les nouveaux mots de passe ne correspondent pas.",
    "Current password is incorrect.": "Le mot de passe actuel est incorrect.",
    "Usernames must be 3-32 characters: lowercase letters, numbers, hyphens.":
        "Le nom d'utilisateur doit faire 3 à 32 caractères : minuscules, "
        "chiffres, tirets.",
    "That family member already has an account.":
        "Ce membre de la famille a déjà un compte.",
    "Can't demote the only remaining admin.":
        "Impossible de rétrograder le dernier administrateur.",
    "Can't disable the only remaining admin.":
        "Impossible de désactiver le dernier administrateur.",
    "Pick an existing family member, or enter a name for a new one.":
        "Choisissez un membre de la famille existant, ou saisissez un nom pour "
        "en créer un.",
    "Provide exactly one of an existing person or a new person's name.":
        "Indiquez soit une personne existante, soit le nom d'une nouvelle — "
        "pas les deux.",
    "Enter a valid date.": "Saisissez une date valide.",

    # --- admin odds and ends -------------------------------------------------
    "(no label)": "(sans intitulé)",
    "Note:": "Note :",
    "One use only": "Usage unique",
    "Reject": "Rejeter",
    "Disable": "Désactiver",
    "Enable": "Activer",
    "{name} (current)": "{name} (actuel)",
    "{name} requested the username {username}.":
        "{name} a demandé le nom d'utilisateur {username}.",
    "Reset {name}'s password": "Réinitialiser le mot de passe de {name}",
    "Share a link with someone so they can write one story for you — no "
    "account, no password of their own. They can't see anything else in the "
    "book.":
        "Partagez un lien avec quelqu'un pour qu'il écrive une histoire pour "
        "vous — sans compte, sans mot de passe. Il ne voit rien d'autre du "
        "livre.",
    "They'll need this new password next time they log in — any device "
    "they're already logged in on will need to log in again too.":
        "Il lui faudra ce nouveau mot de passe à la prochaine connexion — tout "
        "appareil déjà connecté devra se reconnecter aussi.",
    # Account status words and role names, rendered straight from data.
    "active": "actif",
    "revoked": "révoqué",
    "expired": "expiré",
    "used": "utilisé",
    "disabled": "désactivé",
    "pending": "en attente",
    # The "family" role capitalizes to "Family", which already appears
    # above as the person editor's fieldset legend — same word, same
    # translation, so it isn't repeated here.
    "Admin": "Administrateur",

    "Writing a memory": "Écrire un souvenir",
    "The cast — people and the family tree":
        "Les personnages — les personnes et l'arbre généalogique",
    "Reading it back": "Le relire",
    "Photos": "Photos",
    "Voice memos": "Mémos vocaux",
    "Family accounts": "Comptes de famille",
    "Keeping it safe": "Le garder en sécurité",

    # --- the licences page (F53) ---
    "Licences": "Licences",
    "Where it came from": "D'où cela vient",
    "This app is built on work other people gave away for free.":
        "Cette application repose sur le travail que d'autres ont donné "
        "gratuitement.",
    "The licences are here.": "Les licences sont ici.",
    "This book runs on a lot of work that other people gave away. Here is all "
    "of it, and the terms they gave it away under.":
        "Ce livre repose sur beaucoup de travail que d'autres ont donné. Le "
        "voici en entier, avec les conditions dans lesquelles il a été donné.",
    "This app itself": "L'application elle-même",
    "Licensed under the Apache License 2.0. You're free to run it, change it "
    "and share it, as long as the notices stay intact.":
        "Sous licence Apache 2.0. Vous êtes libre de l'utiliser, de la "
        "modifier et de la partager, tant que les mentions restent intactes.",
    "Sent to your browser": "Envoyé à votre navigateur",
    "These are part of the page you are reading right now, so their licences "
    "are reproduced in full — that is what those licences ask for.":
        "Ces éléments font partie de la page que vous lisez en ce moment : "
        "leurs licences sont donc reproduites intégralement — c'est ce que "
        "ces licences demandent.",
    "Licence text unavailable — see this file in the source:":
        "Texte de licence indisponible — voir ce fichier dans les sources :",
    "Running on the server": "Fonctionnant sur le serveur",
    "These never leave the server, so no notice is required — they are listed "
    "because knowing what you depend on is part of depending on it.":
        "Ces éléments ne quittent jamais le serveur : aucune mention n'est "
        "donc requise. Ils sont listés parce que savoir de quoi l'on dépend "
        "fait partie du fait d'en dépendre.",
    "Fonts and pictures": "Polices et images",
    "No webfonts are downloaded — the text you are reading is set in whatever "
    "your own device already had. The illustrations and icons were made for "
    "this project: the ranch pack was generated and then processed by hand, "
    "the orbit pack is drawn in code. No stock imagery or icon set is used "
    "anywhere, and any theme your family makes stays on your own machine.":
        "Aucune police n'est téléchargée — le texte que vous lisez utilise "
        "celles que votre appareil possédait déjà. Les illustrations et les "
        "icônes ont été faites pour ce projet : le thème ranch a été généré "
        "puis retouché à la main, le thème orbit est dessiné en code. Aucune "
        "banque d'images ni jeu d'icônes du commerce n'est utilisé, et tout "
        "thème créé par votre famille reste sur votre propre machine.",
    # Passed through `_()` as a variable, so the template scanner cannot see
    # these — they still need a line each or the page is half-translated.
    "the editor you write stories in":
        "l'éditeur dans lequel vous écrivez les histoires",
    "draws the family tree": "dessine l'arbre généalogique",
    "the graphics library the family tree is built on":
        "la bibliothèque graphique sur laquelle repose l'arbre généalogique",

    # --- strings only static/js/i18n.js reads (see i18n.py's JS_STRINGS) ---
    "Turn the firelight off": "Éteindre la lueur du feu",
    "Turn the firelight on": "Allumer la lueur du feu",
    "Leave full screen": "Quitter le plein écran",
    "Close": "Fermer",
    "Flip": "Changer",
    "Switch camera": "Changer de caméra",
    "Take photo": "Prendre la photo",
    "Retake": "Reprendre",
    "Use photo": "Utiliser la photo",
    "Camera access was denied. You can still add a photo from your files.":
        "L'accès à la caméra a été refusé. Vous pouvez toujours ajouter une "
        "photo depuis vos fichiers.",
    "No camera found on this device.": "Aucune caméra trouvée sur cet appareil.",
    "The camera is busy in another app. Close it and try again.":
        "La caméra est utilisée par une autre application. Fermez-la et "
        "réessayez.",
    "Could not start the camera.": "Impossible de démarrer la caméra.",
    "The camera isn't ready yet — try again in a moment.":
        "La caméra n'est pas encore prête — réessayez dans un instant.",
    "Could not take that photo. Try again.":
        "Impossible de prendre cette photo. Réessayez.",
    "Microphone access was denied.": "L'accès au microphone a été refusé.",
    "Could not save the recording.": "Impossible d'enregistrer l'audio.",
    "Could not delete the recording.": "Impossible de supprimer l'enregistrement.",
    "Recording stopped when the page went to the background. Everything "
    "recorded up to then has been saved.":
        "L'enregistrement s'est arrêté quand la page est passée en "
        "arrière-plan. Tout ce qui avait été enregistré est sauvegardé.",
    "Recording stopped when the microphone became unavailable. Everything "
    "recorded up to then has been saved.":
        "L'enregistrement s'est arrêté quand le microphone est devenu "
        "indisponible. Tout ce qui avait été enregistré est sauvegardé.",
    "Recording stopped when the microphone went silent. Everything recorded "
    "up to then has been saved.":
        "L'enregistrement s'est arrêté quand le microphone est devenu "
        "muet. Tout ce qui avait été enregistré est sauvegardé.",
    "The recording was interrupted. Everything recorded up to then has been "
    "saved.":
        "L'enregistrement a été interrompu. Tout ce qui avait été "
        "enregistré est sauvegardé.",
    "Could not reach the server. The recording is still here — keep this "
    "page open and it will try again.":
        "Impossible de joindre le serveur. L'enregistrement est toujours "
        "là — gardez cette page ouverte et il réessaiera.",
    "Adding the photo…": "Ajout de la photo…",
    "Could not add that photo.": "Impossible d'ajouter cette photo.",
    "Resume": "Reprendre",
    "Saving…": "Enregistrement…",
    "https://...": "https://...",
    "Since": "Depuis",
    "Until (optional)": "Jusqu'à (optionnel)",
    "Remove source": "Supprimer la source",
    "Remove union": "Supprimer l'union",
    "Recenter": "Recentrer",
    "Recenter the family tree": "Recentrer l'arbre généalogique",
    "Could not load the family tree.":
        "Impossible de charger l'arbre généalogique.",
    "Everyone": "Tout le monde",
    "Import failed.": "Échec de l'import.",
    "Could not import. Please check your connection and try again.":
        "Impossible d'importer. Vérifiez votre connexion et réessayez.",
    "Imported {n} story. Reloading…": "{n} histoire importée. Rechargement…",
    "Imported {n} stories. Reloading…": "{n} histoires importées. Rechargement…",
    "Add a partner above first.": "Ajoutez d'abord un·e partenaire ci-dessus.",
    # F66: a photo's own date.
    "Use that date": "Prendre cette date",
    "Dated {date}, from the photo.": "Daté du {date}, d'après la photo.",
    "This photo was taken on {date}.": "Cette photo a été prise le {date}.",
    # F67: new since your last visit.
    "A new page since your last visit": "Une nouvelle page depuis votre dernière visite",
    "{n} new pages since your last visit": "{n} nouvelles pages depuis votre dernière visite",
    "…and one more, marked “new” below.": "…et une autre, marquée « nouveau » plus bas.",
    "…and {n} more, marked “new” below.": "…et {n} autres, marquées « nouveau » plus bas.",
    "new": "nouveau",
    # F68: pages I keep.
    "Kept": "Gardée",
    "Keep this page": "Garder cette page",
    "Pages I keep": "Mes pages gardées",
    "Only the pages you keep. They are kept on this device, and nobody else sees them.":
        "Seulement les pages que vous gardez. Elles sont gardées sur cet appareil, "
        "et personne d'autre ne les voit.",
    # F69: answering a page with a page.
    "In answer to": "En réponse à",
    "Remembered too": "D'autres s'en souviennent",
    "Add your memory of this": "Ajouter votre souvenir",
    "Your memory of": "Votre souvenir de",
    # F70: asking the family a question.
    "A question for you": "Une question pour vous",
    "A question for you, for {book}:": "Une question pour vous, pour {book} :",
    "{name} asks you, for {book}:": "{name} vous demande, pour {book} :",
    "A title (optional)": "Un titre (optionnel)",
    "About “{title}”, {date}.": "À propos de « {title} », {date}.",
    "About “{title}”, {date}. Their answer will sit beside that page.":
        "À propos de « {title} », {date}. Sa réponse se placera à côté de cette page.",
    "Answered": "Répondue",
    "Answered — read it": "Répondue — à lire",
    "Ask someone for theirs": "Demander le sien à quelqu'un",
    "Ask the family": "Demander à la famille",
    "Ask the family a question": "Poser une question à la famille",
    "Expired": "Expirée",
    "Make the link": "Créer le lien",
    "Questions asked": "Questions posées",
    "Send my answer": "Envoyer ma réponse",
    "Send this link to {name} — it is shown only once:":
        "Envoyez ce lien à {name} — il n'est affiché qu'une fois :",
    "Signed (optional)": "Signé (optionnel)",
    "Some memories are only in someone else's head. Ask them a question, and send them the "
    "link: they answer on a page of its own, with no account and no password, and their "
    "answer comes back here as a draft for you to read and publish.":
        "Certains souvenirs ne sont que dans la tête de quelqu'un d'autre. Posez-lui une "
        "question et envoyez-lui le lien : il ou elle répond sur une page à part, sans compte "
        "ni mot de passe, et sa réponse revient ici en brouillon, pour que vous la lisiez et "
        "la publiiez.",
    "The link works once, for {n} day.": "Le lien fonctionne une fois, pendant {n} jour.",
    "The link works once, for {n} days.": "Le lien fonctionne une fois, pendant {n} jours.",
    "This link works once. Your answer is read before it is added to the book.":
        "Ce lien ne fonctionne qu'une fois. Votre réponse est lue avant d'être ajoutée au livre.",
    "This question isn't open anymore — it may have been answered already, withdrawn, or left "
    "too long. Ask whoever sent it to you for a new one.":
        "Cette question n'est plus ouverte — elle a peut-être déjà reçu une réponse, été "
        "retirée, ou attendu trop longtemps. Demandez-en une nouvelle à la personne qui vous "
        "l'a envoyée.",
    "To {name}": "À {name}",
    "Waiting": "En attente",
    "What do you remember about that day?": "Que vous rappelez-vous de ce jour-là ?",
    "What was I like when I was three?": "Comment étais-je à trois ans ?",
    "When was it? (optional)": "C'était quand ? (optionnel)",
    "Who are you asking?": "À qui la posez-vous ?",
    "Withdrawn": "Retirée",
    "Write it the way you would tell it. Take your time — nothing is sent until you press the "
    "button.":
        "Écrivez-le comme vous le raconteriez. Prenez votre temps — rien n'est envoyé avant "
        "que vous appuyiez sur le bouton.",
    "Your answer": "Votre réponse",
    "Your answer has been sent. It becomes a page of the book once it has been read.":
        "Votre réponse a été envoyée. Elle deviendra une page du livre une fois lue.",
    "Your answer is with {name} now. It becomes a page of the book once they have read it.":
        "Votre réponse est maintenant entre les mains de {name}. Elle deviendra une page du "
        "livre une fois lue.",
    "Your question": "Votre question",
    "e.g. Grandma": "ex. Mamie",
    "read it, and publish it.": "lisez-la, et publiez-la.",
    "{name} answered “{question}” —": "{name} a répondu à « {question} » —",
    # F70: what went wrong, said to whoever caused it.
    "Write the question you want to ask.": "Écrivez la question que vous voulez poser.",
    "Say who you are asking.": "Dites à qui vous la posez.",
    "That page can't be asked about.": "On ne peut pas poser de question sur cette page.",
    "Write your answer before sending it.": "Écrivez votre réponse avant de l'envoyer.",
    "This question has already been answered, or was withdrawn.":
        "Cette question a déjà reçu une réponse, ou a été retirée.",
    # F71: catching up from a pile of photos.
    "Catch up from your photos": "Rattraper avec vos photos",
    "Reading the photos…": "Lecture des photos…",
    "Only the first {n} photos are here — pick the rest next time.":
        "Seules les {n} premières photos sont là — choisissez les autres la prochaine fois.",
    "Some of these photos do not say when they were taken. Change the date if it was not today.":
        "Certaines de ces photos ne disent pas quand elles ont été prises. Changez la date si "
        "ce n'était pas aujourd'hui.",
    "One line about this day (optional)": "Une ligne sur ce jour (optionnel)",
    "Day": "Jour",
    "Saving day {i} of {n}…": "Enregistrement du jour {i} sur {n}…",
    "Done: one draft is waiting in Drafts.": "C'est fait : un brouillon attend dans les Brouillons.",
    "Done: {n} drafts are waiting in Drafts.": "C'est fait : {n} brouillons attendent dans les Brouillons.",
    "Could not save {date}. The days before it are saved — try again for the rest.":
        "Impossible d'enregistrer le {date}. Les jours d'avant sont enregistrés — réessayez pour "
        "le reste.",
    "One photo could not be read and was left out.":
        "Une photo n'a pas pu être lue et a été laissée de côté.",
    "{n} photos could not be read and were left out.":
        "{n} photos n'ont pas pu être lues et ont été laissées de côté.",
    "Pick the photos from a holiday, a month, a season. They are sorted by the day each was "
    "taken, and every day becomes a draft — add a line now or later, and publish them from "
    "Drafts when you are ready.":
        "Choisissez les photos d'un voyage, d'un mois, d'une saison. Elles sont rangées par jour "
        "de prise de vue, et chaque jour devient un brouillon — ajoutez une ligne maintenant ou "
        "plus tard, et publiez-les depuis les Brouillons quand vous êtes prêt·e.",
    "Choose photos": "Choisir des photos",
    "Save as drafts": "Enregistrer en brouillons",
    "Open the drafts": "Ouvrir les brouillons",
    "Many photos? Catch up in one go": "Beaucoup de photos ? Tout rattraper d'un coup",
    "Or": "Ou",
    "catch up from your photos.": "rattrapez avec vos photos.",
    # F72: the year, bound
    "{year}, bound": "{year}, relié",
    "{year} is nearly a whole chapter —": "{year} est presque un chapitre entier —",
    "{year} is a whole chapter now —": "{year} est un chapitre entier désormais —",
    "read it bound, or print it.": "lisez-le relié, ou imprimez-le.",
    "From {start} to {end}": "De {start} à {end}",
    "{n} page written": "{n} page écrite",
    "{n} pages written": "{n} pages écrites",
    "{n} photo kept": "{n} photo gardée",
    "{n} photos kept": "{n} photos gardées",
    "This year": "Cette année",
    "The year in photos": "L'année en photos",
    "This year's firsts": "Les premières fois de l'année",
    "The pages": "Les pages",
    "Other years": "Les autres années",
    "The whole book": "Le livre entier",
    # F73: the listening bar
    "Listening": "Écoute",
    "Play": "Lecture",
    "Position in the recording": "Position dans l'enregistrement",
    "Stop listening": "Arrêter l'écoute",
    # F74: videos
    "Video": "Vidéo",
    "Add a video": "Ajouter une vidéo",
    "Uploading the video… {n}%": "Envoi de la vidéo… {n} %",
    "This video is over 1 GB — too big to add.": "Cette vidéo dépasse 1 Go — trop lourde pour être ajoutée.",
    "Added. It is being prepared so that it plays on every device, and will appear on the page in a few minutes.":
        "Ajoutée. Elle est en cours de préparation pour se lire sur tous les appareils, et apparaîtra sur la page dans quelques minutes.",
    "Could not add that video.": "Impossible d'ajouter cette vidéo.",
    "This video is still being prepared — it will be here in a few minutes.":
        "Cette vidéo est encore en préparation — elle sera là dans quelques minutes.",
    "This video could not be converted. The original is kept safe in the story’s folder.":
        "Cette vidéo n'a pas pu être convertie. L'original est conservé dans le dossier de l'histoire.",
}
