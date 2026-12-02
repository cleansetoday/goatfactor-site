# Goat Factor website

Static multipage site for goatfactor.co, served by GitHub Pages from the `main` branch root. No framework and no paid CMS: pages are plain HTML fragments assembled by a small Python script.

## How it works

- `src/pages/*.html`: one file per page. Each starts with a front-matter comment (title, description, path and so on), followed by the page body.
- `src/insights/*.html`: articles. They appear automatically on `/insights/`, in the homepage insights block, in "Keep reading" lists and in `sitemap.xml`.
- `src/videos.json`: every video used on the site (file, poster, title, description, duration).
- `src/build.py`: builds every page into the repository root (for example `src/pages/about.html` becomes `/about/index.html`), plus `sitemap.xml` and `robots.txt`.
- `assets/`: CSS, JavaScript, self-hosted fonts, images and videos.

Build after any change:

```
python3 src/build.py
```

Then commit the generated files along with your source changes and push to `main`. GitHub Pages deploys within a minute or two.

## Create a new page

1. Copy an existing file in `src/pages/` that is closest in shape.
2. Edit the front matter. `path` must start and end with `/`. Give it a unique `title` and `description`.
3. Write the body. Useful shortcuts:
   - `{{cta}}` final call-to-action band, `{{cta_audit}}` audit variant
   - `{{cards /path-a/, /path-b/, /path-c/}}` related-page cards (uses each page's `summary`)
   - `{{video name="hero" autoplay cap="Caption"}}` muted looping video; use `controls` for user-controlled playback, `vertical` for 4:5
4. Link to it from at least one existing page (and from the navigation or footer in `src/build.py` if it is a main page).
5. Run the build.

## Publish an article

1. Add `src/insights/your-slug.html` with front matter: `title`, `description`, `date` (YYYY-MM-DD), `category`, `summary`, optional `updated` and `services` (a service path to recommend).
2. Write the article in plain HTML (h2, h3, p, ul). Add a `Sources` list for factual claims.
3. Run the build. The article is added to the insights page, related lists and sitemap automatically.

## Replace a video

1. Export an MP4 (H.264, `+faststart`) and a JPG poster frame.
2. Put both in `assets/video/` and update the entry in `src/videos.json`.
3. Run the build. Videos load only when they come near the screen, and muted loops pause when off-screen or when the tab is hidden.

## Booking, email and forms

Edit the `SITE` block at the top of `src/build.py`:

- `BOOKING_URL`: your booking page (for example a Google Calendar appointment schedule or a Cal.com link). Until set, `/book-a-call/` shows a notice and is excluded from search engines.
- `CONTACT_EMAIL`: the public email address (for example hello@goatfactor.co once Zoho Mail is live).
- `FORM_ENDPOINT` and `FORM_KEY`: a form service such as Web3Forms (`https://api.web3forms.com/submit` plus your access key). Until set, the contact form is disabled with a clear message and `/contact/` is excluded from search engines. The form never shows a success message unless the service confirms delivery.

## Analytics

None is installed. Buttons carry `data-track` names (for example `cta_book_call_hero`). If you add Plausible or Google Tag Manager, `assets/js/site.js` forwards those events automatically. Form contents are never sent to analytics. If you add analytics that sets cookies, add a consent banner and update the privacy policy first.

## Deploying and rolling back

- Work on a branch, build and check locally with `python3 -m http.server` from the repository root, then merge to `main`.
- The original one-page site is preserved on the `backup-v1-homepage` branch. To roll back, point `main` back at it (only if the new site has a serious problem), or switch GitHub Pages to deploy from that branch.

## Still to verify before launch

- Booking link, public email and form service key (see above).
- Founder details on `/about/` and the homepage.
- Privacy policy and terms wording (written to match the current setup; review recommended).
- DNS: nameservers for goatfactor.co need to point to Cloudflare, then GitHub Pages HTTPS enabled.
