# Human acceptance walkthrough — Bangla and Windows Narrator

**Human result: NOT TESTED.** A Bangla speaker assesses meaning and pronunciation. A regular screen-reader user assesses navigation and speech. One person may cover both roles. A facilitator operates the disposable demo and captures observations. Use aliases and the two generated demo accounts. All recordings in this walkthrough come from the synthetic virtual stethoscope.

## Facilitator setup

1. Test together on the Windows workstation. The patient and doctor (called **reviewer** in the app) use separate accounts on the same local site. Have one person facilitate while the testers take turns at the keyboard. Use Edge, Windows Narrator, 64-bit standard CPython 3.12, Node 24 and pnpm 11.25.0. The synthetic device runs in software. Open PowerShell and run:

   ```powershell
   Set-Location -LiteralPath 'C:\Projects\PulseBridge-AI'
   git status --short --branch
   node --version
   pnpm.cmd --version
   ```

   On the prepared workstation, use the commands below. On a fresh authorized checkout, first run `.\scripts\pulse.ps1 setup` to install the locked dependencies and build the client. If using a non-default standard CPython installation, set `$env:PULSE_PYTHON` to its full executable path before setup. The acceptance run has its own accounts and data directory.

   ```powershell
   & .\.venv\Scripts\python.exe --version
   pnpm.cmd --dir frontend run build
   ```

   Continue when the build succeeds. Keep this PowerShell window open until shutdown.
2. Create a fresh private run. The file named `queue` intentionally occupies the future queue directory in **this new store only**. It makes the first capture fail before it saves audio. The retry case releases it. The pre-existing demo remains available separately.

   ```powershell
   New-Item -ItemType Directory -Path .runtime -Force | Out-Null
   $run = Join-Path (Resolve-Path .runtime).Path ('acceptance-' + [guid]::NewGuid().ToString('N'))
   New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
   Copy-Item -LiteralPath docs/human-acceptance-record.md -Destination (Join-Path $run 'results.md')
   git rev-parse HEAD
   git status --short --branch
   $marker = Join-Path $run 'queue'
   New-Item -ItemType File -Path $marker -Value 'synthetic-capture-fixture' -ErrorAction Stop | Out-Null
   $port = & .\.venv\Scripts\python.exe -c "import socket; s=socket.socket(); s.bind(('127.0.0.1',0)); print(s.getsockname()[1]); s.close()"
   & .\.venv\Scripts\python.exe -m scripts.manage start --data $run --port $port
   ```

3. Open the printed `http://127.0.0.1:<port>` in a normal Edge window for the patient. Press Ctrl+Shift+N for an InPrivate window and open the same URL for the reviewer. Two InPrivate windows can share cookies. Read the `patient` and `reviewer` entries privately with `notepad.exe (Join-Path $run 'demo-accounts.json')`. Each entry has a username and password. Close the file before taking evidence. Leave both windows signed out to begin. At A2 the patient signs in and reaches consent. At A8 the doctor signs in with the reviewer entry and reaches the review queue. Open the blank private record with `notepad.exe (Join-Path $run 'results.md')`. The loopback address works on the machine hosting the run.
4. Use Tab and Shift+Tab for focus, Space for checkboxes, Enter for buttons, arrows for selects, and F5 for reload. Test visible focus once with Narrator off; repeat interactions with Narrator on. Windows+Ctrl+Enter toggles Narrator. Its modifier is normally Caps Lock or Insert. Narrator key+Space toggles scan mode; switch it off for text entry if needed. Narrator key+Alt+X opens Speech Recap. Note the voice, language, verbosity and scan mode actually used. If Bangla speech cannot be evaluated, record that part as BLOCKED. [Microsoft Narrator guide](https://support.microsoft.com/en-us/accessibility/windows/narrator/complete-guide-to-narrator)

## Run the cases in order

For each case, let the tester attempt the task without coaching. Ask them to explain the meaning in their own words **before** reading the expected result. In the results copy, score language and accessibility separately. Record the tab order, actual speech and any facilitator assistance. Text found later by browsing a page does not establish that a change was announced when it happened.

Repeat the entry and focus check in A1 in Bangla, then set the language back to English for A2. For A8–A9 on one workstation, prepare the review first. Place both Edge windows side by side. Immediately after submitting in the reviewer window, switch focus to the patient window with Alt+Tab and listen through the next two refreshes. Record the focus change and timing. If feedback arrives before the patient window has focus, mark the announcement observation inconclusive (BLOCKED) and repeat it with a fresh examination. Assess wording and persistence separately.

|Case|Test steps|Expected result and observation to record|
|---|---|---|
|A1 · Enter by keyboard|In the signed-out patient window, start in English. Tab to **Skip to content**, check its focus outline and press Enter. Tab forward through username, password and sign-in; go back with Shift+Tab. Repeat with Narrator. Read the page headings in scan mode.|The skip link becomes visible and moves focus to main. The next form field is Username. The focus ring follows each interactive control, labels precede their purpose, and the password is masked. Record skipped, obscured or repeated stops.|
|A2 · Switch language with an error present|Enter the synthetic patient username and a deliberately wrong password. Submit with Enter. With the alert still present, Shift+Tab to **Language / ভাষা** and select **বাংলা**. Listen without moving back to the alert. Switch to English, then back to Bangla. Reload to check the language choice. Enter the valid synthetic credentials.|The alert reads “Check your username and password.” and “ব্যবহারকারীর নাম ও পাসওয়ার্ড পরীক্ষা করুন।” in the respective languages. Labels and active error agree on each switch; the selected language persists on reload. Check that the error is announced and focus remains usable.|
|A3 · Understand and operate consent|On **গবেষণায় সম্মতি**, read the text by heading and paragraph. Ask what is stored, why, who reviews it, and what the prototype can do. Tab to the unchecked consent box. Try moving to the disabled confirmation. Toggle the box on, off and on with Space. Activate **সম্মতি নিশ্চিত করুন** only for this fictional scenario.|The tester understands that demo audio, device information and feedback are stored locally for research and the app cannot diagnose or provide emergency care. The checkbox has a meaningful name and announces its state. Confirmation is unavailable until checked. After submission the examination overview is reachable. Record the first focus/announcement on arrival.|
|A4 · Follow recording instructions|Open **নতুন পরীক্ষা**. Select Lung (**ফুসফুস**), **পিঠের ডান পাশ** (right posterior chest), 30 seconds and **Virtual stethoscope A**. Ask the tester to describe the location, duration, source and next action without relying on the illustration. Tab backward once, verify the selections, then activate **পরীক্ষা তৈরি করুন**.|Type and duration expose their selection state; site and device have labels. The placement guide and words convey the same site. The tester understands that the virtual device generates the signal without physical contact. The new detail page identifies the selected session and its starting state.|
|A5 · Distinguish failure from a saved recording|Leave the queue marker in place. On the new session, check **অফলাইন রেকর্ডিং অনুকরণ করুন** and activate **সিমুলেটেড রেকর্ডিং শুরু করুন**. Keep focus in the page and listen through the next refreshes. Ask whether any audio was saved and what to do next.|The final state is **রেকর্ডিং ব্যর্থ হয়েছে**. The explanation says the device could not save audio and there is none in the offline queue. **আবার রেকর্ড করুন** (Retry capture) is reachable. There is no successful upload or saved-offline claim. Record the order of any start, progress and failure speech, and the focus destination if the start control disappears.|
|A6 · Retry and identify the saved state|After A5, the facilitator runs the marker release below. On the same session ensure offline simulation is checked, then choose **আবার রেকর্ড করুন**. Keep the page visible and listen. Reload after **অফলাইনে সংরক্ষিত** appears.|The tester distinguishes “saved offline” from the earlier unsaved failure. The same session offers **পুনঃসংযোগ ও আপলোড** after reload. The final state should be understandable without visually inspecting the badge. Record spontaneous speech separately from text found by navigation.|
|A7 · Reconnect and await review|Activate **পুনঃসংযোগ ও আপলোড**. Leave focus on the page for two refresh cycles (about six seconds), then navigate to **রেকর্ডিংয়ের গুণমান**. Ask what happened and who can review the recording.|The session reaches **পর্যালোচনার জন্য প্রস্তুত**, shows recording quality and does not offer to upload the saved file again. The final state should be announced without stealing focus or repeating on every poll. The simulator can finish between refreshes; record any transient state that could not be observed.|
|A8 · Author a review|In the separate reviewer profile, select বাংলা, sign in as the synthetic reviewer and open the session in **পর্যালোচনার তালিকা**. Using keyboard and Narrator, find **লিখিত পর্যালোচনা**. Check the blank-submit state. Enter the fictional feedback “এটি একটি নমুনা রেকর্ডিং। অনুগ্রহ করে আবার রেকর্ড করুন।” Check **আবার রেকর্ড করার অনুরোধ করুন** with Space. Submit **পর্যালোচনা জমা দিন**.|The text field, repeat control and submit button expose names, roles and states. An empty review cannot be submitted. Exactly one authored review and repeat request appear in the correct session. Record whether completion was announced and whether focus stayed logical.|
|A9 · Receive and interpret feedback|Before A8 submits, park focus on a stable patient control such as **Language / ভাষা**. After submitting, return immediately to the patient window and listen before navigating or reloading. Then navigate by heading to **পর্যালোচকের মতামত**, read the note, switch languages and reload.|The tester can identify that a reviewer responded and requested another recording. The note is available under the feedback heading and persists once. The UI labels switch language and the reviewer's authored Bangla text stays verbatim. Note spontaneous notification, order relative to status, focus and duplicates. Record a missed notification even if the note is discoverable afterward.|
|A10 · Return to history|In the patient window, use keyboard navigation to History and reopen the same examination. Return to the reviewer queue in the other window. Repeat the hardest navigation in the reverse direction with Shift+Tab.|Both people can tell which workspace and examination they are in. Focus is visible and follows a usable order. Patient history exposes their feedback; reviewer-only analysis and export controls stay in the reviewer workspace. Record any keyboard trap, confusing term or focus reset.|

**Facilitator action between A5 and A6.** In the original shell, confirm that the path is the marker from this run. Rename only that file. The next capture creates its own queue directory.

```powershell
if (-not (Test-Path -LiteralPath $marker -PathType Leaf) -or
    (Get-Content -LiteralPath $marker -Raw).Trim() -ne 'synthetic-capture-fixture') {
    throw 'Expected the unused acceptance fixture in this run.'
}
Rename-Item -LiteralPath $marker -NewName 'capture-fault.used' -ErrorAction Stop
```

## Record and close

Use one of PASS, FAIL, BLOCKED or NOT TESTED for each dimension in each case. PASS requires a human observation against the expected result. FAIL records an observed mismatch; BLOCKED records a missing prerequisite. Use NOT TESTED for unattempted steps. Keep an original failed result when adding a retest on a later commit.

|Severity for a finding|Example|
|---|---|
|S1 · Critical|Patient can access another role's private data, consent can be bypassed, or a failed recording is presented as successfully saved. Stop the affected scenario.|
|S2 · Major|A keyboard trap, an unintelligible consent statement, or missing feedback prevents independent completion of a core task.|
|S3 · Moderate|A status change is silent and can be recovered only by navigating back; a mistranslation requires help but the task is still possible.|
|S4 · Minor|An awkward phrase or redundant announcement causes friction without changing meaning or blocking completion.|

Capture only the relevant synthetic UI sentence or focus sequence. Prefer short typed excerpts from Speech Recap over whole desktop screenshots. Never copy credentials, tokens, raw audio, real patient or tester identities into evidence. Record input device, browser and voice versions if known. Use a relative evidence reference such as `A5-note.md` within the private run.

To report a bug, give it an ID such as `A7-01` in `results.md`, duplicate the finding block, and enter the smallest set of steps that reproduces it. Record the expected and actual words, focus or screen state, severity and how often it occurred. For a visual issue, use Win+Shift+S to crop just the synthetic control and save it privately under `$run` as, for example, `A7-01-focus.png`. Link the filename in the record. For a speech issue, record the actual words in order and whether Narrator spoke unprompted. A tester can report a failure with a written observation alone. Give the completed private record to the facilitator on this workstation.

Sign out of both accounts. Restore the tester's original Narrator setting. From the original shell run `.\.venv\Scripts\python.exe -m scripts.manage stop --data $run`; verify **Stopped**. Keep the completed record private and link only an aggregate disposition in release documentation. Mark the human milestone COMPLETE only when both roles have recorded the required passes; retain PARTIAL or BLOCKED and name the affected cases otherwise. [Blank acceptance record](human-acceptance-record.md)
