# Deploying on Streamlit Community Cloud

Streamlit Community Cloud hosts Streamlit apps from a GitHub repository for
free. It installs the packages in `requirements.txt` and runs `app.py`.

## Before you start

- The code must be on the `main` branch of `nhdev890/organic-synthesis-trainer`
  on GitHub (merge the pull request first).
- The repository can be public or private. Community Cloud asks for extra
  permission to read private repositories.
- Check it runs on your computer: `pip install -r requirements.txt` then
  `streamlit run app.py`.

## Deploy it

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with
   **Continue with GitHub**. The first time, approve the permissions it asks for.
2. In the upper-right corner of your workspace, click **Create app**.
3. When it asks "Do you already have an app?", click **Yup, I have an app**.
4. Fill in the form:
   - **Repository:** `nhdev890/organic-synthesis-trainer`
   - **Branch:** `main`
   - **Main file path:** `app.py`
5. **App URL** (optional): choose a subdomain, for example
   `organic-synthesis-trainer`, so the link is
   `https://organic-synthesis-trainer.streamlit.app`. If the name is taken,
   try another.
6. Click **Advanced settings**. Set **Python version** to 3.12 (the default is
   fine). Leave **Secrets** empty: this app doesn't use any. Click **Save**.
7. Click **Deploy**. The first build takes a few minutes while it installs
   Streamlit. When it finishes, the app opens in your browser.
8. Test it: answer a single-step question, try a route question, open the
   Progress tab, then click **Download progress** and check you get a file.

If the build fails, click **Manage app** (bottom right of the app page) to see
the logs. The most common cause is a missing package in `requirements.txt`.

## Add the live link and a screenshot to the README

1. Copy your app's URL from the browser address bar.
2. In `README.md`, replace the line

   ```markdown
   **Live app:** _coming soon_ <!-- Replace with your link, e.g. https://organic-synthesis-trainer.streamlit.app -->
   ```

   with

   ```markdown
   **Live app:** https://organic-synthesis-trainer.streamlit.app
   ```

   using your own URL.
3. Take a screenshot of the app (the Route quiz or Progress tab looks best),
   save it as `docs/screenshot.png`, and replace the screenshot placeholder
   lines with:

   ```markdown
   ![Screenshot of the trainer](docs/screenshot.png)
   ```

4. Commit and push:

   ```bash
   git add README.md docs/screenshot.png
   git commit -m "Add live link and screenshot to README"
   git push
   ```

5. Add the same link to the **About** box of the GitHub repository (the gear
   icon next to "About" on the repository page, then **Website**), so it shows
   at the top of the page.

## After it's live

- **Updates deploy themselves.** Every push to `main` redeploys the app
  within a minute or so.
- **Apps go to sleep.** If nobody opens the app for a while, Community Cloud
  puts it to sleep. The next visitor sees a "wake up" button and waits a few
  seconds. This matters if you put the link in an application: open it
  yourself shortly before someone is likely to look.
- **Progress is not stored on the server.** Each visitor's progress lives in
  their browser tab until they download it. That's deliberate (see "Saving
  your progress" in the README).
