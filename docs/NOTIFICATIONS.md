# Notifications: how they work and how to switch them on

Added in 1.32.1-ah45. People choose **Match started**, **Wickets**, **Result** and **Are you available?** in App Settings (the gear at the top). Nothing is offered in the app until the sender below is running.

## How it works

1. Someone taps **Turn on for this device**. Firebase gives that phone an address, kept at `clubs/<club>/push/<uid>` with their switches. Nobody else in the club can read it.
2. The scorer's phone leaves a short notice at `pushq/` when a match starts, a wicket falls or it finishes. A captain's **Ask** button (Availability → This week) leaves one too.
3. The **sender** (`tools/push/worker.mjs`, a Cloudflare Worker) looks once a minute, sends each notice to the people who want it, and deletes it. Match notices wait 25 seconds first, so an undone wicket is never sent. Expect them within about a minute and a half.
4. At 6 pm UK time the sender also asks players who haven't answered about fixtures in the next 5 days, once for each fixture.

It is separate from `pc-relay`, which it never touches. It is free on Cloudflare's free plan and Firebase's free plan. One run may make 50 calls, so a notice for more than about 40 devices takes an extra minute for each 40.

The same sender can serve a store app later: a phone saved with `k: 'ios'` or `'android'` gets a notice in the form those phones draw themselves.

## Setting up the sender for Dev (about 10 minutes, a Master, once)

**Never paste the key file into a Claude chat, GitHub, Drive or WhatsApp.** It goes from Google straight into Cloudflare.

**A. Make a key that can only do this job**

Don't use Firebase's **Generate new private key** button: that key can manage the whole project, sign-in accounts included. This one can only use the database and send notices.

1. Open https://console.cloud.google.com/iam-admin/serviceaccounts?project=mkcc-dev, signed in with the Google account that owns the Firebase project. Check that **mkcc-dev** shows at the top.
2. Press **Create service account**. Name it `pavilion-push`, then press **Create and continue**.
3. Give it exactly these two roles (type the name in the search box; **Add another role** for the second):
   - **Firebase Realtime Database Admin**
   - **Firebase Cloud Messaging API Admin** (with **API** in the name: the one without it is old and can't send)
4. Press **Continue**, then **Done**. Leave the box about giving other people access empty.
5. In the list, click the new `pavilion-push@…` address → **Keys** → **Add key** → **Create new key** → **JSON** → **Create**. A `.json` file downloads.
6. Open https://console.firebase.google.com/project/mkcc-dev/settings/cloudmessaging and check that **Firebase Cloud Messaging API (V1)** says **Enabled**.

It is safer, not harmless: whoever holds this key can still read and change the whole Dev database, because Google has no smaller database role that can write. Look after it like a password.

**B. Make the Worker in Cloudflare** (the account that has `pc-relay`)
1. Open https://dash.cloudflare.com → **Workers & Pages** → **Create**, and start from the "Hello World" Worker. Name it `pavilion-push-dev` and press **Deploy**. Don't open or change `pc-relay`.
2. Press **Edit code**. Delete what is there, paste the whole of `tools/push/worker.mjs`, and press **Deploy**.
3. Go to the Worker's **Settings** → **Variables and Secrets** → **Add**:
   - type **Text**, name `DB_URL`, value `https://mkcc-dev-default-rtdb.europe-west1.firebasedatabase.app`
   - type **Secret**, name `SERVICE_ACCOUNT`, value: open the downloaded file in Notepad or TextEdit, copy everything, paste it
   - press **Deploy**
4. **Settings** → **Triggers** → **Cron Triggers** → add `* * * * *` (every minute).
5. Delete the downloaded key file from your computer and empty the bin.

**C. Check it**
1. After a minute or two, look in the Firebase database for `pushinfo` at the top level. If it is there, the sender is running.
2. Open the Dev site on your phone → the **gear** (App Settings) → **Turn on for this device** → **Send me a test**.

If `pushinfo` doesn't appear, or the test doesn't arrive, open the Worker → **Logs** and read the error:
- **Google sign-in refused**: the key wasn't pasted whole.
- **Database GET pushq: 401** or **403**: the first role is missing. New roles can take a few minutes to start working.
- **Not sent: 403**: the second role is missing, or it is the old one without **API** in its name.

To check or add a role: https://console.cloud.google.com/iam-admin/iam?project=mkcc-dev, find `pavilion-push@…`, press the pencil. No new key is needed.

## For Live

Do the same with the Live Firebase project: a second Worker, `pavilion-push-live`, with its own `pavilion-push` key made in the Live project (step A there, never the Dev key) and Live's `databaseURL` (it is in Live's `config.js`). Publish the rules first, and add `sw.js sw-push.js` to **extra files** when pressing Release to Live.

## If the key leaks

Google Cloud console → **IAM and admin** → **Service accounts** → `pavilion-push@…` → **Keys** → delete that key. It stops working, and nothing else is affected. Then make a new one (step A5) and replace the `SERVICE_ACCOUNT` secret in Cloudflare.

If you already made a key with **Generate new private key** for the sender, make the new one, replace the secret, check a test notice arrives, then delete that older key under `firebase-adminsdk…` → **Keys**. **Check its date first:** GitHub uses a key of its own from the same list to publish the Dev rules and schedule YouTube streams, and deleting that one stops both.

## Good to know

- **iPhone and iPad:** only from the app on the Home Screen (iOS 16.4 or later). The app explains this.
- **The preview and the Dev site are separate** to a phone: turn notifications on in each. Test areas never get the 6 pm question, only the Ask button's.
- **`sw.js` is the app's one service worker.** Anything else that needs one goes in that file. `sw-push.js` holds only the notification part.
- The tests are `tests/test_notifications.py` (the app) and `tests/push_unit.mjs` (the sender). Nothing real is sent.
