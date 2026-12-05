# PulseBridge research interface

The React and TypeScript client serves two synthetic-account workspaces from one origin. A participant chooses a recording site, duration and device, captures or imports audio, checks quality and reads feedback. An assigned reviewer plays original and filtered audio, inspects waveform and spectrogram previews, compares sessions, exports a JSON summary and can request another recording.

## Install and build

Use Node.js 24 and pnpm 11.25.0. From this directory run

```powershell
pnpm install --frozen-lockfile
pnpm run build
```

The Vite build writes to `dist/`. Start the backend after the first build to mount those assets. Open `http://127.0.0.1:8765/`. Local demo setup creates separate participant and reviewer accounts in the private `demo-accounts.json`. An HTTP-only session cookie authenticates requests. The browser stores only the language preference in local storage.

For development start the backend, then run `pnpm run dev`. Open `http://127.0.0.1:5173/`. Vite proxies `/api` to port 8765. The backend checks the browser origin, so use the documented port. Stop Vite with Ctrl+C.

## Demonstrate the workflow

1. Sign in as the synthetic participant and confirm research consent. The language selector switches between বাংলা and English.
2. Select **New examination**, a heart or lung site, a duration and a managed virtual stethoscope. The anatomical schematic changes with the site.
3. Create the examination and choose **Start simulated capture**. For the offline scenario first check **Simulate an offline capture**. Once **Saved offline** appears, refresh the page and choose **Reconnect and upload**. The device retains its queued audio across the reload.
4. Sign in as the assigned reviewer in a separate browser profile. Open the session, switch the signal view, seek within the recording and change the playback source. Research analysis shows the model outcome or its unavailable/abstained status and available pulse measurements.
5. Submit written feedback and optionally request a repeat. The participant can read the review in session history. A repeat uses a new examination.
6. To upload an authorized research WAV select the manual importer and configure the matching duration. Choose the original mono PCM16 16 kHz file. External virtual, Wokwi and hardware devices send recordings through their assigned device API. Local managed devices and the importer display **Available locally**. An external device displays **Seen within 30 seconds** after recent authenticated contact, or **Offline** when contact is absent or stale. Revoked devices display **Access revoked**.

Visible session data refreshes every three seconds. Capture progress follows server state. Accelerated capture can finish between two refreshes. The canvas uses the analysis preview and playback time. Click the chart or use the keyboard-accessible seek control.

## Executed checks

| Check | Evidence on December 4, 2026 |
|---|---|
| Type check and production bundle | COMPLETE. TypeScript and Vite 6.4.6 built the production assets. |
| Component and presentation tests | COMPLETE. 10/10 passed under Vitest, covering consent, role-specific output, quality flags, placement sites, empty states, bilingual device connection states and the capture-failure retry control. |
| Desktop browser journey | COMPLETE. Playwright drove headless Edge against the running API. It created a 20-second virtual heart recording, observed the quality result and reviewer charts, played filtered audio, downloaded a summary and verified repeat feedback on the participant screen. |
| Mobile browser journey | COMPLETE. A 360 px Edge viewport preserved Bangla across reload, created a 30-second lung capture, recovered the saved offline recording after reload, reached review-ready status, switched language on the session detail and signed out. The page fit the viewport. |
| Assistive technology and translation acceptance | NOT TESTED. Human screen-reader testing and native-speaker acceptance remain open. |
| Physical recording | NOT TESTED. The browser evidence uses the Python virtual stethoscope. |

Run component tests with `pnpm test`. To repeat the live journeys, use a running **synthetic demo** with patient and reviewer accounts. The tests create recordings and reviews. Set `PULSE_BROWSER_URL` and `PULSE_BROWSER_ACCOUNTS` to point to the same demo when overriding defaults.

```powershell
pnpm run test:e2e
```

The suite selects the standard Windows Edge installation when present. Set `PULSE_BROWSER_BINARY` to a supported Chromium executable or install Playwright Chromium with `pnpm exec playwright install chromium` on another platform. The live suite disables traces and screenshots. Private test artifacts are ignored under `.runtime/browser-output/`.

## Reproduce the bilingual sign-in accessibility check

On December 6 the production client passed all 11 component tests and three live Edge journeys. The keyboard journey uses Tab and Enter to activate the skip link, reach the labeled fields and trigger an invalid sign-in. Shift+Tab returns to the language selector. Switching to Bangla updates the active error and a valid synthetic sign-in reaches the Bangla reviewer queue. The regression also reads Edge's accessibility tree and checks the assertive alert and its full text in each language.

For the Windows Narrator check, open the isolated local demo in Edge, start Narrator, submit deliberately invalid synthetic credentials and switch the language with the error still visible. Open Speech Recap with Narrator key + Alt + X. Verify the English message “Check your username and password.” and the Bangla message “ব্যবহারকারীর নাম ও পাসওয়ার্ড পরীক্ষা করুন।” appear as the language changes. In the December 6 run, both complete messages and the required password field appeared in Narrator's own recap. Human evaluation of pronunciation and ease of navigation remains open. [Microsoft Narrator speech recap](https://support.microsoft.com/en-us/accessibility/windows/narrator/chapter-2-narrator-basics)

## Troubleshooting

- **Connection error on sign-in.** Check API health, the loopback port and the development proxy. Retry from the sign-in page.
- **Device already has an open examination.** Open that session in History and complete its capture/upload, or select another registered device.
- **External device awaiting upload.** Use its capture control or CLI. The in-app capture button controls the managed simulator.
- **Capture failed.** The device could not save a complete recording. After resolving the capture or storage issue, choose **Retry capture**. A queued recording displays **Saved offline** and can be uploaded with **Reconnect and upload**.
- **Model unavailable or abstained.** Review the classifier status and its reason in the reviewer view. A missing artifact, incompatible input or poor recording can prevent a result.
- **Edge closes at startup in a restricted environment.** Run the suite in an authorized local desktop environment with headless browser execution available.

For urgent symptoms, seek emergency care immediately. Bangladesh Police lists 999 as the national emergency service. [Bangladesh Police hotline list](https://www.police.gov.bd/en/hot_line_number)
