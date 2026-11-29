# Brand images

- `social-preview.png` (1280×640): the repository's social preview, shown on link cards. GitHub accepts it only
  through the web UI: repository **Settings → General → Social preview → Edit → Upload an image**.
- `eshana-avatar.png` (512×512): the three-ring gimbal mark of the site and favicon, for an organisation or profile
  avatar (GitHub shows the owner's avatar beside a repository's name; a repository has no icon of its own).

Both are rendered from the HTML beside them with headless Chrome:

    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --hide-scrollbars \
      --window-size=1280,640 --screenshot=$PWD/social-preview.png file://$PWD/social-preview.html
