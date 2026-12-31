# Notifications: how they work and how to switch them on

Added in 1.32.1-ah45. People choose **Match started**, **Wickets**, **Result** and **Are you available?** in Me → Account Settings. Nothing is offered in the app until the sender below is running.

## How it works

1. Someone taps **Turn on for this device**. Firebase gives that phone an address, kept at `clubs/<club>/push/<uid>` with their switches. Nobody else in the club can read it.
2. The scorer's phone leaves a short notice at `pushq/` when a match starts, a wicket falls or it finishes. A captain's **Ask** button (Availability → This week) leaves one too.
3. The **sender** (`tools/push/worker.mjs`, a Cloudflare Worker) looks once a minute, sends each notice to the people who want it, and deletes it. Match notices wait 25 seconds first, so an undone wicket is never sent. Expect them within about a minute and a half.
4. At 6 pm UK time the sender also asks players who haven't answered about fixtures in the next 5 days, once for each fixture.

It is separate from `pc-relay`, which it never touches. It is free on Cloudflare's free plan and Firebase's free plan. One run may make 50 calls, so a notice for more than about 40 devices takes an extra minute for each 40.

The same sender can serve a store app later: a phone saved with `k: 'ios'` or `'android'` gets a notice in the form those phones draw themselves.

## Team and event news, and calendar links (1.32.1-ah72)

The sender also tells people when a team is published or changed, and when an event moves or is cancelled (switch **Team and events**, on unless switched off). It answers people's own calendar links too. To add this to a sender that is already running, once the ah72 rules are published:

1. Cloudflare → `pavilion-push-dev` → **Edit code** → replace everything with the whole of `tools/push/worker.mjs` → **Deploy**.
2. **Settings** → **Variables and Secrets** → **Add**: type **Text**, name `PUBLIC_URL`, value the Worker's own address (shown on its first page, like `https://pavilion-push-dev.<name>.workers.dev`, no slash at the end) → **Deploy**.
3. After a minute, Match Centre → **Events** shows **Turn on my calendar link**.

`SERVICE_ACCOUNT`, `DB_URL` and the every-minute trigger stay as they are. A calendar link holds a secret: whoever has it can read that person's club events. **Stop the link** ends it at once, and it stops by itself when someone leaves the club.

## Setting up the sender for Dev (about 10 minutes, a Master, once)

**Never paste the key file into a Claude chat, GitHub, Drive or WhatsApp.** It goes from Firebase straight into Cloudflare.

**A. Get the key from Firebase**
1. Open https://console.firebase.google.com/project/mkcc-dev/settings/serviceaccounts/adminsdk
2. Press **Generate new private key**, then **Generate key**. A `.json` file downloads.
3. In the same settings, open the **Cloud Messaging** tab and check that **Firebase Cloud Messaging API (V1)** says **Enabled**.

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
2. Once this version is merged into Dev, open the Dev site on your phone → **Me** → **Account Settings** → **Turn on for this device** → **Send me a test**.

If `pushinfo` doesn't appear, open the Worker → **Logs** and read the error. "Google sign-in refused" means the key wasn't pasted whole.

## For Live

Do the same with the Live Firebase project: a second Worker, `pavilion-push-live`, with Live's own key and Live's `databaseURL` (it is in Live's `config.js`). Publish the rules first, and add `sw.js sw-push.js` to **extra files** when pressing Release to Live.

## If the key leaks

Google Cloud console → IAM → Service accounts → `firebase-adminsdk…` → **Keys** → delete that key. Then do step A again and replace the secret.

## Good to know

- **iPhone and iPad:** only from the app on the Home Screen (iOS 16.4 or later). The app explains this.
- **The preview and the Dev site are separate** to a phone: turn notifications on in each. Test areas never get the 6 pm question, only the Ask button's.
- **`sw.js` is the app's one service worker.** Anything else that needs one goes in that file. `sw-push.js` holds only the notification part.
- The tests are `tests/test_notifications.py` (the app) and `tests/push_unit.mjs` (the sender). Nothing real is sent.
