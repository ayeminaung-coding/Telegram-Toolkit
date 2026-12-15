# Telegram Toolkit

Free, open-source Telegram tools that you run on your own computer, with your own bot.

| Tool | What it does |
|---|---|
| 🔀 **Video merger bot** | Forward it the parts of a video in order, send `/merge`, and it sends back **one full video**. |
| 🤖 **Channel poster for AI agents (MCP)** | Lets an AI agent such as Claude Code post videos with a title and description to your channels and groups, then edit, delete or list those posts. |

Both use the same bot and the same `.env` settings. Use the merger alone, or add
the poster later. Setting one up doesn't change the other.

**Contents:** [What you need](#what-you-need) · [Set up the bot](#1-create-your-bot) ·
[Keep it running](#7-keep-it-running) ·
[Post videos with an AI agent](#post-videos-with-an-ai-agent-mcp) ·
[Commands](#commands) · [FAQ](#faq) · [မြန်မာ](#မြန်မာ)

---

## The video merger bot

```
You:  [forward part 1] [part 2] ... [finale]     ← the bot reacts 👍 to each
Bot:  📥 41 parts received · 1.2 GB · 3h 12m      [🔀 Merge now]
You:  /merge   (or press the button)
Bot:  ⏳ Queued · 41 parts · 1.2 GB · position 1
Bot:  ⬇️ Downloading 12/41 (310 MB / 1.2 GB)
Bot:  🔧 Merging… (2 parts need converting)
Bot:  ⬆️ Uploading 64%
Bot:  [full video]  "Drama title
                     ✅ Full version · 41 parts · 3h 12m"
```

- Handles files up to 2 GB each way. Longer results are split into pieces automatically.
- Parts with different sizes or formats are converted so the merge still plays.
- Only you and the people you allow can use your bot.
- There's nothing to host or pay for. It runs while your computer is on.

---

## What you need

- A computer running Windows, Linux or macOS that can stay on while merges run.
- **Python 3.10 or newer**.
- **ffmpeg** (free video tool).
- Free disk space of about **3× the size of the videos** you merge.
- A Telegram account.

## 1. Create your bot

1. In Telegram, open **@BotFather** and send `/newbot`.
2. Choose a name and a username. BotFather gives you a **bot token** (it looks like
   `123456:ABC-...`). Keep it secret.

## 2. Get your API ID and hash

1. Go to <https://my.telegram.org> and log in with your phone number.
2. Open **API development tools** and create an app (any name).
3. Copy the **App api_id** and **App api_hash**.

The bot needs these to send and receive files up to 2 GB. Telegram's normal bot
API stops at 20 MB.

## 3. Install

### Windows
1. Install Python from <https://www.python.org/downloads/> and tick **"Add Python to PATH"**.
2. Install ffmpeg: open PowerShell and run `winget install ffmpeg`.
3. Download this project (green **Code** button → **Download ZIP**) and unzip it.
4. In the project folder, open PowerShell and run:
   ```
   python -m pip install .
   ```

### Linux (Ubuntu/Debian)
```bash
sudo apt install python3 python3-venv ffmpeg git
git clone https://github.com/ayeminaung-coding/Telegram-Toolkit.git telegram-toolkit && cd telegram-toolkit
python3 -m venv .venv && . .venv/bin/activate
pip install .
```

### macOS
```bash
brew install python ffmpeg git
git clone https://github.com/ayeminaung-coding/Telegram-Toolkit.git telegram-toolkit && cd telegram-toolkit
python3 -m venv .venv && . .venv/bin/activate
pip install .
```

## 4. Configure

Copy `.env.example` to `.env` and fill it in:

| Setting | Required | What it does |
|---|---|---|
| `API_ID` / `API_HASH` | yes | From my.telegram.org |
| `BOT_TOKEN` | yes | From @BotFather |
| `ADMIN_ID` | yes | Your Telegram user ID (see step 5) |
| `ALLOWED_USER_IDS` | no | Member IDs, comma-separated |
| `ALLOW_EVERYONE` | no | `true` lets anyone use your bot (default `false`) |
| `LANGUAGE` | no | Default language, `en` or `my` (Burmese). Each person can change their own with `/language` |
| `DOWNLOAD_DIR` | no | Temporary files (default `./downloads`) |
| `DATA_DIR` | no | Login session and database (default `./data`) |
| `MAX_PARTS` | no | Parts per merge (default 200) |
| `MAX_JOB_MB` | no | Largest total download per merge (default 4000). Admin is exempt |
| `MAX_QUEUE` | no | Merges waiting at once (default 10) |
| `MAX_CONCURRENT_JOBS` | no | Merges running at the same time (default 1) |
| `MAX_UPLOAD_MB` | no | Split results larger than this (default 1950) |
| `SEND_AS` | no | `video` (plays in Telegram) or `document` (file) |
| `MERGE_MODE` | no | `fast` (default) or `safe` (always converts everything; slow) |
| `OFFLINE_WARN_HOURS` | no | Warn users after the bot was off this long (default 6) |
| `TZ` | no | Time zone for times the bot shows, e.g. `Asia/Yangon` (Docker only) |

## 5. First run

```bash
python -m tgmerger
```

If something is missing, the bot lists exactly what to fix and exits.

**Finding your user ID:** set `ADMIN_ID=0` for now, start the bot, send it
`/myid`, put the number in `ADMIN_ID`, and restart.

## 6. Add members

Each member sends `/myid` to the bot and gives you the number. Then either:
- send the bot `/allow 123456789` (and `/deny 123456789` to remove someone), or
- add the IDs to `ALLOWED_USER_IDS` in `.env` and restart.

`/users` lists everyone who is allowed.

## 7. Keep it running

**Docker (any OS):**
```bash
mkdir -p data downloads        # create these first so they belong to you
docker compose up -d --build
```
On Linux, if your user ID isn't 1000 (check with `id -u`), start it with
`UID=$(id -u) GID=$(id -g) docker compose up -d --build`.
This restarts automatically after reboots (`restart: unless-stopped`). Your
login and database stay in `./data`.

**Linux (systemd).** Create `/etc/systemd/system/tgmerger.service`:
```ini
[Unit]
Description=Telegram Toolkit video merger bot
After=network-online.target

[Service]
WorkingDirectory=/home/YOU/telegram-toolkit
ExecStart=/home/YOU/telegram-toolkit/.venv/bin/python -m tgmerger
Restart=on-failure
User=YOU

[Install]
WantedBy=multi-user.target
```
Then run `sudo systemctl enable --now tgmerger`.

**Windows.** Open **Task Scheduler** → **Create Basic Task** → trigger **When I log
on** → action **Start a program**:
- Program: `python`
- Arguments: `-m tgmerger`
- Start in: your project folder

## Post videos with an AI agent (MCP)

This project also includes a small **MCP server**. It lets an AI agent, such as Claude Code,
post videos from your computer to your Telegram channels and groups through your bot,
with a title and description. It runs next to the merger bot (Docker or not), uses its
own login (`data/poster.session`), and doesn't change how merging works.

**1. Install** (in the project folder, outside Docker):
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install ".[mcp]"
```

**2. Let the bot post.** Add your bot to each channel as an **admin with "Post messages"**
(and "Edit"/"Delete messages" if you want the agent to change posts). In a group, add it
as a member that can send media. Private and public chats work the same way.

**3. Connect your agent.** For Claude Code (use full paths):
```bash
claude mcp add telegram-poster -- /full/path/telegram-toolkit/.venv/bin/python -m tgmerger.poster --env /full/path/telegram-toolkit/.env
```
Other MCP clients: copy [.mcp.json.example](.mcp.json.example) and fix the paths.

**Apps that connect with a URL and a token** (web or cloud AI apps) can't start a program
on your computer, so run the server as a small web server instead:

1. Add a long random token to `.env` (the server prints one for you if it's missing):
   ```
   POSTER_TOKEN=paste-a-long-random-string-here
   ```
2. Start it. With Docker, `docker compose up -d --build` already runs it next to the merger
   bot as the `poster` service, and it restarts after reboots. It can read videos under your
   home folder (read-only) at their usual paths; set `VIDEOS_DIR` to limit it to one folder.
   Without Docker, run it and leave it running:
   ```bash
   .venv/bin/python -m tgmerger.poster --env /full/path/telegram-toolkit/.env --http
   ```
   Either way it listens on `http://127.0.0.1:8765/mcp` on this computer only.
3. Give it a public HTTPS address. With [Tailscale](https://tailscale.com) (free, no card):
   ```bash
   tailscale funnel --bg 8765
   ```
   It prints an address like `https://your-pc.your-tailnet.ts.net`. Turn it off with
   `tailscale funnel --https=443 off`.
4. In the AI app, add a custom MCP server with:
   - **URL:** `https://your-pc.your-tailnet.ts.net/mcp`
   - **Token:** your `POSTER_TOKEN`. It's sent as the header `Authorization: Bearer <token>`.

Anyone with the URL and token can post as your bot to your saved chats and upload video
files from your computer, so keep the token secret. If it leaks, change it in `.env` and
restart. The AI app only works while your computer and the server are on.

**4. Ask for what you want**, for example:
> Save @mychannel as drama. Then post /home/me/videos/ep1.mp4 to drama with the title
> "Episode 1" and the description "The finale 🎬".

For a **private channel**, use a link to any of its posts (right-click a post →
**Copy Post Link**, like `https://t.me/c/1234567890/5`) or its ID (`-1001234567890`).

**Tools the agent gets:** `add_chat`, `list_chats`, `remove_chat`, `post_video`,
`edit_post`, `delete_post`, `list_posts`, `create_topic`, `add_topic`, `list_topics`,
`list_topic_icons`.

**Groups with topics.** Turn on **Topics** in the group's settings and make the bot an admin
with **Manage topics**. Then you can ask, for example:
> Create a topic "Episode 1" with the 🎬 icon in forum, then post /home/me/videos/ep1.mp4 into it.

Topic icons must be one of Telegram's topic emoji (📺 🎬 🔥 ⭐️ and about 100 more); the agent
can see them all with `list_topic_icons`.

Telegram doesn't let bots list a group's topics. The agent knows the topics it created,
plus any you give it with a topic link (**Copy link** on the topic, like
`https://t.me/c/1234567890/45`) through `add_topic`.

**Limits:** title plus description up to 1024 characters; files up to `MAX_UPLOAD_MB`
(default 1950 MB); no scheduled posts (Telegram doesn't allow bots to schedule); the bot
can only post where you added it.

## Commands

| Command | Who | What it does |
|---|---|---|
| `/merge` | members | Merge the videos you forwarded |
| `/list` | members | How many videos are waiting, total size and length |
| `/cancel` | members | Stop your merge (parts go back to your list), or clear the list |
| `/status` | members | Your merge's state and place in the queue |
| `/myid` | anyone | Show your Telegram user ID |
| `/help` (or `/start`) | anyone | Guide with buttons: how to merge, order, problems, commands |
| `/language` | anyone | Choose English or မြန်မာ for yourself |
| `/allow <id>` / `/deny <id>` / `/users` | admin | Manage members |

## FAQ

**The parts arrived in the wrong order.** Select all the posts in the channel and forward
them in one go; Telegram keeps the order. If the bot sees that the parts don't
match the channel's order, it asks whether to merge them as sent or sorted.

**The result came in two pieces.** Bots can upload at most 2 GB per file, so longer
results are split. Each piece's caption says (1/2), (2/2) and so on.

**"Not enough disk space".** A merge needs up to 3× the size of its parts while it
runs. Free some space and press **Retry**.

**"The bot was offline…" message.** Telegram only keeps a bot's missed messages
for a limited time. If the bot was off for a long time, check `/list` and forward
again any part that has no 👍.

**Some channels can't be forwarded.** Channels with "Restrict saving content" turned on
block forwarding, and the bot won't try to get around that.

**A merged video glitches at a join.** Set `MERGE_MODE=safe` in `.env` and merge
again. It's slower, but every part is converted to the same format.

**Is anything sent anywhere else?** The bot and the poster only talk to Telegram. There's
no telemetry, no ads and no branding added to your videos. If you use the poster, your AI
agent sees what you ask it and what the tools return, such as titles, file paths and post
links. Whatever your agent's provider does with that is up to that provider.

**The agent says the bot can't post in a channel.** Add the bot to that channel as an admin
with "Post messages", then ask again.

## မြန်မာ

**Telegram Toolkit** မှာ tool နှစ်ခု ပါပါတယ်: ဗီဒီယိုပေါင်းတဲ့ bot နဲ့ AI agent က channel/group တွေထဲ ဗီဒီယိုတင်ပေးနိုင်တဲ့ MCP server ပါ။

ဒီ bot က Telegram channel တွေက ဗီဒီယိုအပိုင်းတွေကို ဗီဒီယိုတစ်ခုတည်း အဖြစ်
ပေါင်းပေးတဲ့ အခမဲ့ open-source bot ဖြစ်ပါတယ်။ ကိုယ့်ကွန်ပျူတာပေါ်မှာ run ရပါတယ်။

**Setup အဆင့် ၅ ဆင့်:**
1. @BotFather မှာ `/newbot` နဲ့ bot ဖန်တီးပြီး token ယူပါ။
2. <https://my.telegram.org> မှာ API ID နဲ့ API hash ယူပါ။
3. Python နဲ့ ffmpeg ထည့်သွင်းပြီး ဒီ project folder ထဲမှာ `pip install .` run ပါ။
4. `.env.example` ကို `.env` အဖြစ် copy ကူးပြီး token, API ID, API hash, ADMIN_ID ဖြည့်ပါ။ (`LANGUAGE=my` ဆိုရင် bot က မြန်မာလို ပြောပါမယ်)
5. `python -m tgmerger` နဲ့ စတင်ပါ။

**အသုံးပြုပုံ:** ဗီဒီယိုအပိုင်းတွေကို အစဉ်လိုက် forward လုပ်ပါ (အပိုင်းတိုင်းမှာ 👍 ပြပါမယ်)၊ ပြီးရင် `/merge` ပို့ပါ။

**Commands:** `/help` လမ်းညွှန် · `/language` ဘာသာစကား · `/merge` ပေါင်းမယ် · `/list` စောင့်နေတဲ့ ဗီဒီယိုများ · `/cancel` ရပ်မယ်/ဖျက်မယ် · `/status` အခြေအနေ · `/myid` ကိုယ့် ID · `/allow` `/deny` `/users` (admin အတွက်)

**AI agent နဲ့ ဗီဒီယိုတင်ခြင်း (MCP):** bot ကို channel မှာ admin ("Post messages") အဖြစ် ထည့်ပါ၊ `pip install ".[mcp]"` run ပြီး အပေါ်က "Post videos with an AI agent (MCP)" အပိုင်းအတိုင်း ချိတ်ပါ။ ပြီးရင် agent ကို ဗီဒီယိုဖိုင်၊ ခေါင်းစဉ်နဲ့ ဖော်ပြချက်ပေးပြီး channel/group ထဲ တင်ခိုင်းလို့ရပါတယ်။ Topics ဖွင့်ထားတဲ့ group မှာ bot ကို "Manage topics" admin ပေးထားရင် topic အသစ်ဖွင့်ခိုင်းပြီး အဲ့ topic ထဲ တင်ခိုင်းလို့ရပါတယ်။

## License

MIT. Free to use, change and share. See [LICENSE](LICENSE).
