# Aiguillage

Trier, classer et résumer ses discussions Claude et ChatGPT.

- `index.html` : l'appli web (GitHub Pages : `https://taf-roissy.github.io/AI/aiguillage/`)
- `extension/` : extension Chrome (Manifest V3) qui relie l'appli aux comptes Claude / ChatGPT déjà connectés dans Chrome (liste, lecture, suppression). Les requêtes sont exécutées dans un onglet claude.ai / chatgpt.com, avec la session de l'utilisateur. Ces API sont internes et non officielles : elles peuvent changer.
- `aiguillage-extension.zip` : la même extension zippée, à charger via `chrome://extensions` → Mode développeur → Charger l'extension non empaquetée.

Les thèmes, le classement et les résumés sont stockés dans le navigateur (localStorage), avec export/import JSON dans les réglages. La clé API Claude (résumés) reste dans le navigateur et n'est jamais commitée.
