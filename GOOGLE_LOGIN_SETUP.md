# Turning on "Sign in with Google"

Until you do this, the app runs in **local mode**: no login, one user, everything as before.
After you do this, every visitor must sign in with a Google (Gmail) account. Each person gets their own
chats and their own documents and cannot see anybody else's.

You need a free Google account. This takes about 10 minutes. The button names in Google Cloud Console change
from time to time, so look for the closest match.

## 1. Create the Google login (OAuth client)

1. Open **console.cloud.google.com** and sign in. Make sure you type the address correctly.
2. Top bar: **Select a project → New project**. Name it `mynq-ai` and create it. Select it.
3. Open **APIs & Services → OAuth consent screen** (newer menus call it **Google Auth platform**).
   - Choose **External**.
   - App name: `MyNQ AI`. User support email and developer email: your own Gmail.
   - Save and continue. You do not need to add extra scopes (the default `openid`, `email`, `profile` are enough).
   - While the app is in **Testing** status, **only the Gmail addresses you add as "Test users" can sign in**
     (up to 100). Add yourself and anybody you want to allow. This is also a free, built-in allow-list.
4. Open **APIs & Services → Credentials → Create credentials → OAuth client ID**.
   - Application type: **Web application**. Name: `mynq-ai-web`.
   - **Authorized redirect URIs → Add URI**:
     `http://localhost:8501/oauth2callback`
     (when you host the app online later, also add `https://YOUR-APP-ADDRESS/oauth2callback`).
   - Create. Google shows a **Client ID** and a **Client secret**. Keep this window open.

## 2. Put the values into `.streamlit/secrets.toml`

1. Copy the template:
   ```powershell
   cd "C:\MyNQ AI"
   Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
   code .streamlit\secrets.toml
   ```
2. Fill in `client_id` and `client_secret` from Google (inside the quotes, no spaces).
3. Make a random `cookie_secret` (this signs the login cookie) and paste it too:
   ```powershell
   [Convert]::ToBase64String((1..32 | ForEach-Object { Get-Random -Maximum 256 }) -as [byte[]])
   ```
4. Save the file. **`secrets.toml` is ignored by git. Never commit it and never paste its values into a chat.**

## 3. (Optional) Limit who may use the app

In `.env` add the Gmail addresses that may sign in, comma separated:

```
ALLOWED_EMAILS=you@gmail.com,friend@gmail.com
```

Empty means "every Google account that Google lets in" (see the Testing note above).

## 4. Keep your old documents

Documents uploaded before login existed have no owner, so signed-in users cannot see them. Give them an owner once:

```powershell
python migrate_legacy.py --owner you@gmail.com --shared sample_company_policy.txt
```

- Everything without an owner becomes **yours** (private).
- Files named after `--shared` become visible to **every** signed-in user (good for a sample document).

Documents you add with `python ingest.py` can be made visible to everybody with `python ingest.py --owner shared`.

## 5. Run and sign in

```powershell
streamlit run app.py
```

The home page now shows **Sign in with Google**. After you sign in you see **Start chat**, and the sidebar shows
your name and a **Log out** button.

## What to know

- **Your keys are shared.** All users use your Groq key and your Astra DB. Many users can use up the free limits.
  The allow-list (step 3) or the Testing-mode test users (step 1) keep this under control.
- **You can still see everything.** Documents are separated per user for the app, but as the owner of the Astra DB
  you can open all of them in the Astra website. Tell your users.
- Only the **hash** of an email is stored with documents and used in chat file names; the email itself is not.
- Online hosting is a separate step: put the same values into the host's **Secrets** box instead of a file, and
  add the host's `/oauth2callback` address to Google's redirect URIs.
- The `ask_me.py` page stays public and does not use login.
