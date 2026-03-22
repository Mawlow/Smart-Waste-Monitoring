# Smart Trash Bin – MIT App Inventor Notification Guide

This guide walks you through building a **mobile monitoring app** in MIT App Inventor that receives **full-bin alerts** from your Smart Trash Bin Flask server over Wi‑Fi and shows a clear notification when a bin needs to be emptied.

---

## How it works

1. **ESP32** sends bin fill level and status to the **Flask server** (already implemented).
2. **Flask server** exposes a **public API**: `GET /api/alerts` — returns which bins are currently **full**.
3. **Mobile app** (MIT App Inventor) on the **same Wi‑Fi** as the server **polls** this URL every 30 seconds **automatically** (no button tap needed).
4. When the response says one or more bins are full, the app **shows a notification in the status bar** so you see it even when the app is **minimized**.

No login is required for the alerts endpoint, so the app only needs the server IP and port.

---

## Prerequisites

- Flask server running on a computer (e.g. `192.168.1.100:5000`).
- Phone/tablet and computer on the **same Wi‑Fi network** as the Flask server.
- At least one trash bin registered in the web app, with ESP32 sending readings (so the server can mark a bin as “full”).

---

## Step 1: Create a new project in MIT App Inventor

1. Go to **[https://appinventor.mit.edu](https://appinventor.mit.edu)** and sign in.
2. Click **Create Apps** → **Start new project**.
3. Name the project (e.g. **SmartTrashAlerts**).
4. You will see the **Designer** (Screen1).

---

## Step 2: Add components (Designer)

Add these components from the **Palette** onto **Screen1**:

### User interface

| Component        | Palette        | Purpose |
|------------------|----------------|---------|
| **TextBox**      | User Interface | User enters Flask server URL (e.g. `192.168.1.100:5000`). |
| **Button**       | User Interface | “Check alerts” or “Start monitoring”. |
| **Label**        | User Interface | Show status: “Checking…”, “No full bins”, or list of full bins. |
| **Notifier**     | User Interface | Pop-up alert when a bin is full (“Bin needs to be emptied!”). |

### Connectivity and logic

| Component | Palette    | Purpose |
|-----------|------------|---------|
| **Web**   | Connectivity | HTTP GET to `http://<server>/api/alerts`. |
| **Clock** | Sensors     | Timer to poll alerts every 30 seconds. |

### Rename components (in Properties)

- **TextBox** → `ServerUrlTextBox` (or keep default and use that name in blocks).
- **Button** → `CheckAlertsButton` (e.g. text: “Check alerts” or “Start monitoring”).
- **Label** → `StatusLabel` (e.g. initial text: “Enter server IP:port and tap Check alerts.”).
- **Web** → `Web1`.
- **Clock** → `PollClock`. Set **TimerInterval** = **30000** (30 s). Set **TimerAlwaysFires** = **checked** so the timer keeps running when the app is minimized.
- **Notifier** → `Notifier1`.

### Suggested layout

- At the top: a **Label** “Server (IP:port):” and the **TextBox** (e.g. placeholder `192.168.1.100:5000`).
- Below: **Button** “Start monitoring”.
- Below that: a **Label** (StatusLabel) that can show multiple lines (e.g. “No full bins” or “Bin A – Cafeteria: 95% full”).

---

## Step 3: Blocks – Set the alerts URL and request

In the **Blocks** editor:

1. **When CheckAlertsButton.Click**  
   - Get the text from the TextBox (e.g. `ServerUrlTextBox.Text`).  
   - **Important – avoid Error 1109 (invalid URL):** The URL must be exactly like `http://172.16.17.52:5000/api/alerts` with **no extra quotes** inside it. So:
     - **Trim** the text (remove spaces at start/end). Use **Text** → **trim**.
     - **Remove any double-quote characters** from the input (so if the user or the keyboard added `"172.16.17.52:5000"`, you get `172.16.17.52:5000`). Use **Text** → **replace all**: replace `"` with empty text (or **split** at `"` and **join** the parts).
   - Build the URL from the **cleaned** text only:  
     `join("http://", cleanedServerText, "/api/alerts")`  
     Example: cleaned text = `172.16.17.52:5000` → URL = `http://172.16.17.52:5000/api/alerts`.  
   - Set **Web1.Url** to this URL.  
   - Call **Web1.Get** (to request the alerts).  
   - Optionally set **StatusLabel.Text** to “Checking…” so the user sees that the app is working.

2. **When Web1.GotText**  
   - This runs when the server responds. The response is in **Web1.ResponseText** (JSON string).  
   - You will parse the JSON and, if there are full bins, show a notification and update the label.

---

## Step 4: Parse the JSON response

The server returns JSON like this:

```json
{
  "full_bins": [
    {
      "id": 1,
      "name": "Bin A",
      "location": "Cafeteria",
      "fill_level": 95,
      "status": "full",
      "last_update": "2025-03-15T12:00:00"
    }
  ],
  "count": 1,
  "message": "1 bin needs emptying"
}
```

In MIT App Inventor you parse JSON with the **Web** component’s “Get JSON value” or the **Control** / **Text** blocks.

- Use **Web1.GetValue** (or “get value from JSON” from the Web drawer) to read:
  - `message` → e.g. “1 bin needs emptying”.
  - `count` → number of full bins.
  - `full_bins` → list of bins.

Suggested logic in **Web1.GotText**:

1. Get **count** from the response (path `count`).
2. If **count** &gt; 0:
   - Call **Notifier1.ShowNotification** with title `Trash bin full` and message from the server (e.g. “1 bin needs emptying”) so the user sees it **in the status bar even when the app is minimized**.
   - Optionally also **Notifier1.ShowAlert** if you want a pop-up when the app is open.
   - Build a list of lines for the label (e.g. for each bin: “Name – Location: fill_level% full”) and set **StatusLabel.Text** to that text.
3. If **count** = 0:
   - Set **StatusLabel.Text** to “No bins need emptying” (or “No full bins”).
   - Do not show a notification.

---

## Step 5: Show the notification (even when app is minimized)

To get notified **without opening the app or tapping the button**, use a **status bar notification**:

- **Notifier1.ShowNotification**  
  - In the **Notifier** drawer, use **ShowNotification** (not ShowAlert). It has two text inputs: **message** and optionally **title**.  
  - **Title:** e.g. `Trash bin full`  
  - **Message:** use the server’s **message** (e.g. “1 bin needs emptying”) or “A bin needs to be emptied.”  
  - This shows a notification in the **Android status bar / notification tray**, so the user sees it even when the app is **minimized**.

- **Notifier1.ShowAlert** (optional)  
  - You can also call **ShowAlert** for a pop-up when the app is in the foreground.

- **StatusLabel.Text**  
  - When there are full bins: e.g. one line per bin:  
    `Bin A – Cafeteria: 95% full`  
  - When there are none:  
    `No bins need emptying.`

If you have a **list** of full bins in the JSON, you can loop (e.g. “for each item in list”) and build this string, or show the first bin’s name/location and “+ N more” if count &gt; 1.

---

## Step 6: Auto-poll every 30 seconds (notify when app is minimized)

So the phone gets notified **without opening the app or tapping the button**:

1. Set **PollClock.TimerInterval** to **30000** (30 seconds).
2. Set **PollClock.TimerAlwaysFires** to **checked** (in the Clock’s Properties). This lets the timer keep firing when the app is in the background so you still get notifications when minimized.
3. **When Screen1.Initialize** (or when the user taps “Start monitoring”):  
   - Enable the Clock: set **PollClock.TimerEnabled** to **true** so polling starts. Optionally save the server URL from the TextBox to **TinyDB** so it’s available when the Clock fires in background.
4. **When PollClock.Timer**  
   - Build the alerts URL from the saved server URL or **ServerUrlTextBox.Text** (clean trim and remove quotes as in Step 3).  
   - Set **Web1.Url** to that URL and call **Web1.Get**.  
   - (No button tap needed – the Clock runs every 30 s automatically.)
5. **When Web1.GotText**  
   - Parse the JSON. If **count** &gt; 0, call **Notifier1.ShowNotification** with title “Trash bin full” and message from the server. The notification will appear in the **status bar** even if the app is minimized.

**Button “Start monitoring”:** when clicked, (1) clean and save the server URL, (2) set **PollClock.TimerEnabled** = true, (3) optionally do one immediate Web.Get. After that, the Clock handles the rest; the user can minimize the app and will still get notifications when a bin is full.

**Note:** On some Android devices, battery optimization may pause the app after a while. If notifications stop when the app is minimized for a long time, ask the user to disable battery optimization for this app in Settings → Apps → Smart Trash Alerts → Battery.

---

## Step 7: Test on the same Wi‑Fi

1. Start the **Flask server** on your computer (e.g. `python run.py` or `flask run`). Note the computer’s IP (e.g. `192.168.1.100`) and port (e.g. `5000`).
2. On your phone, connect to the **same Wi‑Fi**.
3. In the app, enter **192.168.1.100:5000** in the TextBox (no `http://` needed if you add it in code).
4. Tap “Check alerts”. You should see either “No bins need emptying” or a list of full bins and a notification.
5. To test “full” alerts: in the web dashboard, use a bin that receives data from ESP32 and wait until it reports **full**, or temporarily add test data so one bin’s latest reading is “full”, then tap “Check alerts” again.

---

## API reference (for the app)

- **URL:** `GET http://<SERVER_IP>:<PORT>/api/alerts`  
  Example: `http://192.168.1.100:5000/api/alerts`

- **Authentication:** None.

- **Response (JSON):**
  - `full_bins`: list of bins with `status == "full"`. Each has: `id`, `name`, `location`, `fill_level`, `status`, `last_update`.
  - `count`: number of full bins.
  - `message`: short text, e.g. “1 bin needs emptying” or “No bins need emptying”.

The app only needs to read **count** and **message** to show a notification, and **full_bins** to show which bins to empty.

---

## Troubleshooting

- **Error 1109: “The specified url is not valid” (e.g. `http://"172.16.17.52:5000"/api/alerts`):**  
  The URL contains **extra double quotes** around the IP:port. Fix it when building the URL:
  1. Get the TextBox text, then **trim** it (Text → trim).
  2. **Remove all double-quote characters** from that text. In Blocks: use **Text** → **replace all** with search string `"` (one double quote) and replace with empty text. (Or: **split at** `"`, then **join** the list with empty text.)
  3. Build the URL only from this cleaned text: `join("http://", cleanedText, "/api/alerts")`.  
  Correct URL has no quotes inside: `http://172.16.17.52:5000/api/alerts`.

- **No response / connection error:**  
  - Phone and server must be on the **same Wi‑Fi**.  
  - Server firewall must allow incoming connections on the Flask port (e.g. 5000).  
  - Use the computer’s **local IP** (e.g. 192.168.x.x), not `localhost`.

- **“No bins need emptying” but bin is full:**  
  - Ensure the ESP32 is sending readings to the Flask server and the bin is registered with the correct BIN_ID.  
  - Check the web dashboard: the bin’s latest status should be “full”.

- **App Inventor and HTTPS:**  
  - For local Wi‑Fi, `http://` is fine. If you later use a public server with HTTPS, use `https://` in the URL.

---

## Quick reference: alerts URL

- **Full URL:** `http://<SERVER_IP>:<PORT>/api/alerts`
- **Example:** `http://192.168.1.100:5000/api/alerts`
- **Method:** GET (no body, no login). Build this in the app from the user-entered IP:port.

---

## Summary checklist

- [ ] New MIT App Inventor project; components: TextBox, Button, Label, Notifier, Web, Clock.
- [ ] Clock: TimerInterval = 30000, **TimerAlwaysFires = checked** (so it runs when app is minimized).
- [ ] “Start monitoring” button: clean server URL, set PollClock.TimerEnabled = true, optionally do one Web.Get.
- [ ] When PollClock.Timer: build URL from saved/TextBox server URL, Web1.Get (no button tap needed).
- [ ] Web.GotText parses JSON: `count`, `message`, `full_bins`.
- [ ] If count &gt; 0: call **Notifier1.ShowNotification** (title “Trash bin full”, message from server) so the phone notifies **even when the app is minimized**; set label to list of full bins.
- [ ] If count = 0: set label to “No bins need emptying”.
- [ ] Test: Start monitoring, then **minimize the app**; use the dashboard “Simulate bin full” button and wait up to 30 s – a status bar notification should appear.

After this, the app polls the server every 30 seconds. When a bin is full, the phone shows a **status bar notification** so the user is notified even without opening the app or tapping the button. On some devices, disable battery optimization for the app if notifications stop after long minimization.
