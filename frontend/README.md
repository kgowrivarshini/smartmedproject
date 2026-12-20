# SmartMed Frontend (HTML / CSS / JavaScript)

No build tools needed. The UI follows the 10-screen reference design (teal / white / light-blue). It talks to the backend only through the REST API, so it can be hosted anywhere and later wrapped as a mobile app.

## Run
1. Start the backend first (see `SmartMed_Backend/README.md`) on port 8000.
2. In this folder: `python serve.py` (use this instead of `python -m http.server`: on some Windows PCs that command serves .js files with the wrong type and the buttons do nothing)
3. Open **http://localhost:5500** (use Chrome or Edge – best voice support). Do not open the HTML files by double-clicking.
4. API address is set in **`js/config.js`** (`API_BASE`). Backend CORS allows any origin by default.

Login: mobile `9876543210` / password `Demo@1234` (after `python seed.py` in the backend).

## Files
`login, register, dashboard, medicines, add_medicine, voice_reminder, reminder_alert, family_alert, doctors, sos .html` · `js/common.js` (API client, toast, voice, alarm, polling) · `js/pages.js` (one function per screen) · `css/style.css` · `assets/`.
Note: the reference registration screen has no password field, so a *Password* (and optional *Email*) field was added – needed for login.

## Testing each screen
1. **Login** – wrong password shows an error; 👁️ toggles password; correct login opens the dashboard.
2. **Register** – fill all three sections → account created and logged in. Duplicate mobile shows an error.
3. **Dashboard** – welcome name, counts, next medicine, today's schedule, guardian number, 4 tiles, ☰ menu / logout.
4. **My Medicines** – list, ✏️ edit, 🗑️ delete (with confirmation), "Add Medicine".
5. **Add/Edit Medicine** – save with daily or weekly (pick weekdays) repeat; it appears in the list.
6. **Voice Assistant** – tap తెలుగు / English / हिंदी (voice preview plays), ▶ Play Reminder, 🎙️ mic command (Chrome).
7. **Reminder Alert** – on Voice Assistant press **Test a reminder now** → alarm + spoken reminder + countdown. Press *I Took Medicine* (recorded) or *Snooze*.
8. **Family Alert** – trigger a test reminder and don't press anything. Set `CONFIRM_WINDOW_MINUTES=1` in the backend `.env` to wait only 1 minute; the page opens automatically, showing *Not Confirmed*. Try Notify Guardian / Send SMS (DEMO mode logs them) and Call Guardian.
9. **Doctors** – search, *Book Appointment*, choose date + slot, confirm; see it under *My Appointments*; booking the same slot again fails. Cancel works.
10. **SOS** – SOS asks for confirmation first; add/remove emergency contacts; Call Guardian opens the phone dialer.

## Browser limits to know
* Browsers allow sound/speech only after you have interacted with the page once; use the "Play voice again" button if the first announcement is silent.
* Reminders ring only while SmartMed is open in a tab (the page asks the server every 15 s). True background alarms need the mobile app (below).
* Telugu/Hindi speech needs a Telugu/Hindi voice installed on the device (Android/Chrome and Windows language packs usually provide one). Otherwise the browser may be silent or use a default voice.

## Later: converting to Android / iOS
A website does **not** become a finished mobile app automatically. Phase 2 plan with Capacitor:
1. Host the backend on a public **HTTPS** server (use a MySQL service, strong `SECRET_KEY`, set `CORS_ORIGINS`). Set `API_BASE` in `js/config.js` to that URL (mobile apps block plain http).
2. In this folder: `npm init -y && npm i @capacitor/core @capacitor/cli @capacitor/android @capacitor/ios` then `npx cap init SmartMed com.college.smartmed --web-dir=.` and `npx cap add android` (iOS needs a Mac + Xcode: `npx cap add ios`). Copy changes with `npx cap sync`, open with `npx cap open android`.
3. Replace browser-only features with plugins:
   * Alarms/notifications when the app is closed → `@capacitor/local-notifications` (Android 12+ needs the *exact alarm* permission and battery-optimisation exemption; iOS limits notification count) and server push via Firebase Cloud Messaging.
   * Voice → `@capacitor-community/text-to-speech` (Telugu/Hindi voices depend on the phone).
   * Microphone → `@capacitor-community/speech-recognition`, add microphone permission texts (AndroidManifest / Info.plist).
   * Calls → keep `tel:` links. SMS stays on the server (Twilio).
4. Store the token with `@capacitor/preferences` (or secure storage) instead of `localStorage`, and test on real devices. Publishing needs a Google Play / Apple developer account.
