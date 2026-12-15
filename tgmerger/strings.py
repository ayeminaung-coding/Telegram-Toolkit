"""All user-facing text, in English (en) and Burmese (my).

To add a language, copy the "en" block, translate every value and keep the
{placeholders} unchanged, then add it to LANGUAGES. tests/test_strings.py
checks that keys and placeholders match.

Guide pages use Telegram markdown (**bold**).
"""

from __future__ import annotations

# Code -> name shown on the language buttons (always in its own language).
LANGUAGES: dict[str, str] = {"en": "English", "my": "မြန်မာ"}

# Commands shown in Telegram's Menu button: (command, description in both languages).
MENU_COMMANDS: list[tuple[str, str]] = [
    ("merge", "🔀 Merge the forwarded parts · အပိုင်းတွေကို ပေါင်းမယ်"),
    ("list", "📋 Parts waiting · စောင့်နေတဲ့ အပိုင်းများ"),
    ("status", "📊 Merge progress · ပေါင်းနေတဲ့ အခြေအနေ"),
    ("cancel", "🛑 Stop or clear the list · ရပ်မယ် / ဖျက်မယ်"),
    ("help", "📖 Guide · လမ်းညွှန်"),
    ("language", "🌐 Language · ဘာသာစကား"),
    ("myid", "🪪 Your Telegram ID · သင့် ID"),
]

STRINGS: dict[str, dict[str, str]] = {
    "en": {
        "not_allowed": "⛔ You can't use this bot yet.\n🪪 Send this ID to the bot's admin: {user_id}",
        "duplicate": "🔁 This video is already in your list.",
        "parts_limit": "⚠️ Up to {max} parts per merge.\n👉 Send /merge, or /cancel to start over.",
        "need_two": "🎞 Forward at least 2 videos to merge.",
        "received": ("📥 {n} parts received\n💾 {size} · ⏱ {duration}\n\n"
                     "➕ Forward more parts, or\n🔀 press Merge (or send /merge) when all are in."),
        "btn_merge": "🔀 Merge now",
        "already_merging": "⏳ Your merge is still in progress. Please wait, or send /cancel.",
        "queue_full": "🚦 The bot is busy right now. Please try again later.",
        "too_big": "⚠️ These parts add up to {size}. One merge can be at most {max}.",
        "queued": "⏳ Queued\n🎞 {n} parts · 💾 {size}\n🔢 Position {position}",
        "order_prompt": "🔀 The parts aren't in the same order as in the channel. How should I merge them?",
        "btn_as_sent": "📨 Merge as sent",
        "btn_sort": "🔢 Sort by channel order",
        "btn_cancel": "❌ Cancel",
        "btn_retry": "🔁 Retry",
        "btn_discard": "🗑 Discard",
        "downloading": "⬇️ Downloading part {i}/{n}\n💾 {done} / {total}",
        "merging": "🔧 Merging…\n🎬 {reencode} parts need converting",
        "uploading": "⬆️ Uploading {percent}%",
        "done_caption": "{title}\n✅ Full version · 🎞 {n} parts · ⏱ {duration}",
        "failed": "❌ Merge failed: {reason}",
        "err_disk": "💽 not enough disk space (need {need}, free {free})",
        "err_missing": "🔍 a part is no longer available — please forward it again",
        "cancelled": "🛑 Cancelled.",
        "cleared": "🧹 Cleared {n} videos.",
        "nothing_waiting": "📭 No videos waiting.",
        "list": "📋 {n} videos waiting\n💾 {size} · ⏱ {duration}",
        "status_none": "💤 No merge in progress.",
        "status": "📊 Status: {state} · 🔢 position: {position}",
        "myid": "🪪 Your Telegram ID: {user_id}",
        "restarted": "🔄 The bot restarted. Your merge will start again.",
        "offline_warn": (
            "⚠️ The bot was offline from {since} to {until}.\n"
            "📋 Check /list and re-forward any part without a 👍."
        ),
        "allowed": "✅ {user_id} can now use the bot.",
        "denied": "🚫 {user_id} can no longer use the bot.",
        "users": "👥 Allowed users: {ids}",
        "language_prompt": "🌐 Choose your language · ဘာသာစကား ရွေးပါ",
        "language_set": "✅ Language: English 🇬🇧",
        "btn_language": "🌐 Language",
        "btn_back": "⬅️ Back",
        "btn_g_merge": "📖 How to merge",
        "btn_g_order": "🔢 Order & finale",
        "btn_g_problems": "🛠 Problems",
        "btn_g_commands": "⌨️ Commands",
        "btn_g_admin": "👑 Admin",
        "btn_g_post": "📢 Posting",
        "guide_home_admin": "\n\n📢 **New:** post videos to your channels and groups with an AI agent. Tap 📢 Posting.",
        "guide_post": (
            "📢 **Post videos to channels and groups**\n\n"
            "🤖 An AI agent (like Claude Code) on the computer running this bot can post your "
            "video files to channels and groups, with a title and description.\n\n"
            "1️⃣ Make this bot an admin of the channel with ✍️ Post messages (in a group: a "
            "member that can send media). Private and public chats both work.\n"
            "2️⃣ Connect the agent once: see \"Post videos with an AI agent (MCP)\" in the "
            "README.\n"
            "3️⃣ Ask the agent, for example: \"Save @mychannel as drama, then post "
            "/home/me/ep1.mp4 to drama with the title Episode 1\"\n\n"
            "🔒 **Private channel:** give a link to any post in it (Copy Post Link).\n"
            "📏 **Limits:** title + description up to 1024 characters, files up to 2 GB.\n"
            "✏️ The agent can also edit, delete and list the posts it made."
        ),
        "guide_home": (
            "👋 **Welcome!** I join video parts into one full video. 🎬\n\n"
            "🚀 **Quick start**\n"
            "1️⃣ Forward the parts to me in order (each gets a 👍)\n"
            "2️⃣ Press 🔀 Merge now, or send /merge\n"
            "3️⃣ Wait ⏳ and I'll send back the full video 🎉\n\n"
            "👇 Tap a topic to learn more."
        ),
        "guide_merge": (
            "📖 **How to merge**\n\n"
            "1️⃣ Open the channel and select the parts: long-press a post 👆, then tap the "
            "others. Go in order: part 1, 2, 3… up to the finale 🏁\n"
            "2️⃣ Tap ↪️ Forward and choose this bot 🤖\n"
            "3️⃣ Each part gets a 👍. After a moment I show 📥 how many parts I have\n"
            "4️⃣ Press 🔀 Merge now (or send /merge)\n"
            "5️⃣ Watch the progress: ⬇️ downloading → 🔧 merging → ⬆️ uploading\n"
            "6️⃣ The full video 🎬 arrives here. Its caption is part 1's title\n\n"
            "💡 Forgot a part? Forward it before you press Merge. 📋 /list shows what I have."
        ),
        "guide_order": (
            "🔢 **Order and finale**\n\n"
            "➡️ I merge the parts in the order you forward them.\n"
            "📦 Forward all parts of one drama in one go, first to last (finale 🏁 last).\n"
            "🔀 If the order differs from the channel's, I ask: merge as sent, or sort by "
            "channel order.\n"
            "🏷 Captions like \"part 12+13\" or \"အပိုင်း ၄၁\" don't matter, only the order does.\n"
            "🧹 Wrong part in the list? Send /cancel to clear it and forward again."
        ),
        "guide_problems": (
            "🛠 **Problems**\n\n"
            "👎 **No 👍 on a part:** it isn't a video file, or it's already in your list.\n"
            "✂️ **The video came in pieces:** Telegram allows 2 GB per file, so long videos "
            "are split. Captions say (1/2), (2/2).\n"
            "❌ **Merge failed:** press 🔁 Retry. If it keeps failing, forward the parts again.\n"
            "🔒 **A channel won't let you forward:** the channel blocks it, and I can't get "
            "around that.\n"
            "😴 **No answer from the bot:** the computer running it may be off. Try later.\n"
            "🛑 **Want to stop:** send /cancel. Your parts go back to the list."
        ),
        "guide_commands": (
            "⌨️ **Commands**\n\n"
            "🔀 /merge – merge the parts you forwarded\n"
            "📋 /list – how many parts are waiting\n"
            "🛑 /cancel – stop a merge, or clear the list\n"
            "📊 /status – where your merge is in the queue\n"
            "🌐 /language – change the language\n"
            "📖 /help – this guide\n"
            "🪪 /myid – your Telegram ID (give it to the admin to get access)\n\n"
            "💡 Tap the ☰ Menu button next to the message box to see these."
        ),
        "guide_admin": (
            "👑 **For the admin**\n\n"
            "➕ Add a member: ask them to send /myid, then send /allow 123456789\n"
            "➖ Remove a member: /deny 123456789\n"
            "👥 See members: /users\n"
            "⚙️ Settings (size limits, default language, split size) are in the .env file. "
            "🔄 Restart the bot after changing it."
        ),
    },
    "my": {
        "not_allowed": "⛔ ဒီ bot ကို သုံးခွင့်မရှိသေးပါ။\n🪪 ဒီ ID ကို bot admin ဆီ ပို့ပေးပါ: {user_id}",
        "duplicate": "🔁 ဒီဗီဒီယိုက စာရင်းထဲမှာ ရှိပြီးသားပါ။",
        "parts_limit": "⚠️ တစ်ကြိမ်ကို အပိုင်း {max} ခုအထိသာ ရပါတယ်။\n👉 /merge ပို့ပါ (သို့) /cancel နဲ့ ပြန်စပါ။",
        "need_two": "🎞 ပေါင်းဖို့ ဗီဒီယို အနည်းဆုံး ၂ ခု forward လုပ်ပေးပါ။",
        "received": ("📥 အပိုင်း {n} ခု ရောက်ပြီ\n💾 {size} · ⏱ {duration}\n\n"
                     "➕ ကျန်တဲ့အပိုင်းတွေ ဆက် forward လုပ်ပါ\n"
                     "🔀 အားလုံးရောက်ရင် ပေါင်းမယ် ကိုနှိပ်ပါ (သို့) /merge ပို့ပါ။"),
        "btn_merge": "🔀 ပေါင်းမယ်",
        "already_merging": "⏳ သင့်ဗီဒီယိုကို ပေါင်းနေဆဲပါ။ ပြီးတဲ့အထိ စောင့်ပေးပါ (သို့) /cancel ပို့ပါ။",
        "queue_full": "🚦 Bot အလုပ်များနေပါတယ်။ ခဏနေမှ ပြန်ကြိုးစားပေးပါ။",
        "too_big": "⚠️ အပိုင်းတွေ စုစုပေါင်း {size} ရှိပါတယ်။ တစ်ကြိမ်ကို {max} အထိသာ ပေါင်းနိုင်ပါတယ်။",
        "queued": "⏳ တန်းစီထားပါပြီ\n🎞 {n} ပိုင်း · 💾 {size}\n🔢 အမှတ်စဉ် {position}",
        "order_prompt": "🔀 အပိုင်းတွေရဲ့ အစဉ်က channel ထဲက အစဉ်နဲ့ မတူပါဘူး။ ဘယ်လို ပေါင်းမလဲ?",
        "btn_as_sent": "📨 ပို့တဲ့အတိုင်း ပေါင်းမယ်",
        "btn_sort": "🔢 Channel အစဉ်အတိုင်း စီမယ်",
        "btn_cancel": "❌ မလုပ်တော့ဘူး",
        "btn_retry": "🔁 ထပ်ကြိုးစားမယ်",
        "btn_discard": "🗑 ဖျက်မယ်",
        "downloading": "⬇️ ဒေါင်းလုဒ်ဆွဲနေပါတယ် {i}/{n}\n💾 {done} / {total}",
        "merging": "🔧 ပေါင်းနေပါတယ်…\n🎬 format ပြောင်းရမယ့် အပိုင်း {reencode} ခု",
        "uploading": "⬆️ တင်နေပါတယ် {percent}%",
        "done_caption": "{title}\n✅ အပြည့်အစုံ · 🎞 {n} ပိုင်း · ⏱ {duration}",
        "failed": "❌ ပေါင်းလို့ မရပါ: {reason}",
        "err_disk": "💽 disk နေရာ မလောက်ပါ (လိုအပ်: {need}၊ ကျန်: {free})",
        "err_missing": "🔍 အပိုင်းတစ်ခုကို မရနိုင်တော့ပါ — ပြန် forward လုပ်ပေးပါ",
        "cancelled": "🛑 ရပ်လိုက်ပါပြီ။",
        "cleared": "🧹 ဗီဒီယို {n} ခုကို ဖယ်ရှားလိုက်ပါပြီ။",
        "nothing_waiting": "📭 စောင့်နေတဲ့ ဗီဒီယို မရှိပါ။",
        "list": "📋 ဗီဒီယို {n} ခု စောင့်နေပါတယ်\n💾 {size} · ⏱ {duration}",
        "status_none": "💤 ပေါင်းနေတဲ့ အလုပ် မရှိပါ။",
        "status": "📊 အခြေအနေ: {state} · 🔢 အမှတ်စဉ်: {position}",
        "myid": "🪪 သင့် Telegram ID: {user_id}",
        "restarted": "🔄 Bot ပြန်စတင်ခဲ့ပါတယ်။ သင့်ဗီဒီယိုကို ထပ်ပေါင်းပေးပါမယ်။",
        "offline_warn": (
            "⚠️ Bot က {since} ကနေ {until} အထိ offline ဖြစ်နေခဲ့ပါတယ်။\n"
            "📋 /list ကို စစ်ပြီး 👍 မရတဲ့ အပိုင်းတွေကို ပြန် forward လုပ်ပေးပါ။"
        ),
        "allowed": "✅ {user_id} ကို ခွင့်ပြုလိုက်ပါပြီ။",
        "denied": "🚫 {user_id} ကို ခွင့်ပြုချက် ပြန်ရုပ်လိုက်ပါပြီ။",
        "users": "👥 ခွင့်ပြုထားသူများ: {ids}",
        "language_prompt": "🌐 Choose your language · ဘာသာစကား ရွေးပါ",
        "language_set": "✅ ဘာသာစကား: မြန်မာ 🇲🇲",
        "btn_language": "🌐 ဘာသာစကား",
        "btn_back": "⬅️ နောက်သို့",
        "btn_g_merge": "📖 ပေါင်းနည်း",
        "btn_g_order": "🔢 အစဉ်နဲ့ ဇာတ်သိမ်း",
        "btn_g_problems": "🛠 ပြဿနာများ",
        "btn_g_commands": "⌨️ Commands",
        "btn_g_admin": "👑 Admin",
        "btn_g_post": "📢 Channel တင်ရန်",
        "guide_home_admin": "\n\n📢 **အသစ်:** AI agent နဲ့ ကိုယ့် channel နဲ့ group တွေထဲ ဗီဒီယိုတင်လို့ ရပါပြီ။ 📢 Channel တင်ရန် ကိုနှိပ်ပါ။",
        "guide_post": (
            "📢 **Channel နဲ့ Group ထဲ ဗီဒီယိုတင်ခြင်း**\n\n"
            "🤖 ဒီ bot run ထားတဲ့ ကွန်ပျူတာပေါ်က AI agent (Claude Code လို) က ဗီဒီယိုဖိုင်တွေကို "
            "ခေါင်းစဉ်နဲ့ ဖော်ပြချက်တွေပါ channel နဲ့ group တွေထဲ တင်ပေးနိုင်ပါတယ်။\n\n"
            "1️⃣ ဒီ bot ကို channel မှာ ✍️ Post messages ခွင့်ပါတဲ့ admin အဖြစ် ထည့်ပါ (group မှာဆို "
            "media ပို့ခွင့်ရှိတဲ့ member)။ Private ရော public ရော ရပါတယ်။\n"
            "2️⃣ Agent ကို တစ်ခါပဲ ချိတ်ရပါမယ်: README ထဲက \"Post videos with an AI agent (MCP)\" "
            "အပိုင်းကို ကြည့်ပါ။\n"
            "3️⃣ Agent ကို ခိုင်းပါ၊ ဥပမာ: \"@mychannel ကို drama အဖြစ် သိမ်းပြီး "
            "/home/me/ep1.mp4 ကို Episode 1 ခေါင်းစဉ်နဲ့ drama ထဲ တင်ပါ\"\n\n"
            "🔒 **Private channel:** အဲ့ဒီ channel ထဲက post တစ်ခုရဲ့ link (Copy Post Link) ကို ပေးပါ။\n"
            "📏 **ကန့်သတ်ချက်:** ခေါင်းစဉ် + ဖော်ပြချက် စာလုံး 1024 အထိ၊ ဖိုင် 2 GB အထိ။\n"
            "✏️ Agent က သူတင်ထားတဲ့ post တွေကို ပြင်၊ ဖျက်၊ စာရင်းကြည့်လို့လည်း ရပါတယ်။"
        ),
        "guide_home": (
            "👋 **မင်္ဂလာပါ!** ဗီဒီယိုအပိုင်းတွေကို ဗီဒီယိုတစ်ခုတည်းအဖြစ် ပေါင်းပေးပါတယ်။ 🎬\n\n"
            "🚀 **အမြန်စတင်နည်း**\n"
            "1️⃣ အပိုင်းတွေကို အစဉ်လိုက် forward လုပ်ပါ (အပိုင်းတိုင်းမှာ 👍 ပြပါမယ်)\n"
            "2️⃣ 🔀 ပေါင်းမယ် ကိုနှိပ်ပါ (သို့) /merge ပို့ပါ\n"
            "3️⃣ ခဏစောင့်ပါ ⏳ ဗီဒီယိုအပြည့်အစုံကို ပြန်ပို့ပေးပါမယ် 🎉\n\n"
            "👇 အသေးစိတ်သိချင်ရင် အောက်က ခေါင်းစဉ်ကို နှိပ်ပါ။"
        ),
        "guide_merge": (
            "📖 **ပေါင်းနည်း**\n\n"
            "1️⃣ Channel ကိုဖွင့်ပြီး အပိုင်းတွေကို ရွေးပါ: post တစ်ခုကို ဖိထားပြီး 👆 "
            "ကျန်တာတွေကို နှိပ်ပါ။ အပိုင်း ၁၊ ၂၊ ၃… ဇာတ်သိမ်းပိုင်း 🏁 အထိ အစဉ်လိုက် ရွေးပါ\n"
            "2️⃣ ↪️ Forward ကိုနှိပ်ပြီး ဒီ bot 🤖 ကို ရွေးပါ\n"
            "3️⃣ အပိုင်းတိုင်းမှာ 👍 ပြပါမယ်။ ခဏနေရင် 📥 ရောက်ပြီးသား အပိုင်းအရေအတွက်ကို ပြပါမယ်\n"
            "4️⃣ 🔀 ပေါင်းမယ် ကိုနှိပ်ပါ (သို့) /merge ပို့ပါ\n"
            "5️⃣ အခြေအနေကို ပြပေးပါမယ်: ⬇️ ဒေါင်းလုဒ် → 🔧 ပေါင်း → ⬆️ တင်\n"
            "6️⃣ ဗီဒီယိုအပြည့်အစုံ 🎬 ဒီမှာ ရောက်လာပါမယ်။ Caption က အပိုင်း ၁ ရဲ့ ခေါင်းစဉ်ပါ\n\n"
            "💡 အပိုင်းကျန်ခဲ့ရင် မပေါင်းခင် forward လုပ်လိုက်ပါ။ 📋 /list နဲ့ ရောက်ပြီးသားတွေကို ကြည့်နိုင်ပါတယ်။"
        ),
        "guide_order": (
            "🔢 **အစဉ်နဲ့ ဇာတ်သိမ်းပိုင်း**\n\n"
            "➡️ Forward လုပ်တဲ့ အစဉ်အတိုင်း ပေါင်းပါတယ်။\n"
            "📦 ဇာတ်လမ်းတစ်ခုရဲ့ အပိုင်းအားလုံးကို ပထမပိုင်းကနေ ဇာတ်သိမ်းပိုင်း 🏁 အထိ "
            "တစ်ခါတည်း forward လုပ်ပါ။\n"
            "🔀 Channel ထဲက အစဉ်နဲ့ မတူရင် ပို့တဲ့အတိုင်း ပေါင်းမလား၊ channel အစဉ်အတိုင်း "
            "စီမလား မေးပါမယ်။\n"
            "🏷 \"part 12+13\"၊ \"အပိုင်း ၄၁\" လို caption တွေက အရေးမကြီးပါ။ အစဉ်ပဲ အရေးကြီးပါတယ်။\n"
            "🧹 မှားတဲ့အပိုင်း ပါသွားရင် /cancel နဲ့ စာရင်းဖျက်ပြီး ပြန် forward လုပ်ပါ။"
        ),
        "guide_problems": (
            "🛠 **ပြဿနာများ**\n\n"
            "👎 **👍 မပြရင်:** ဗီဒီယိုဖိုင် မဟုတ်လို့ (သို့) စာရင်းထဲ ရှိပြီးသားမို့ပါ။\n"
            "✂️ **ဗီဒီယို အပိုင်းလိုက် ရောက်လာရင်:** Telegram က ဖိုင်တစ်ခုကို 2 GB အထိသာ "
            "ခွင့်ပြုလို့ ခွဲပို့ပါတယ်။ Caption မှာ (1/2)၊ (2/2) ပါပါတယ်။\n"
            "❌ **ပေါင်းလို့ မရရင်:** 🔁 ထပ်ကြိုးစားမယ် ကိုနှိပ်ပါ။ ထပ်မရရင် အပိုင်းတွေကို "
            "ပြန် forward လုပ်ပါ။\n"
            "🔒 **Channel က forward ခွင့်မပေးရင်:** Channel က ပိတ်ထားလို့ပါ။ Bot က ကျော်လို့ မရပါ။\n"
            "😴 **Bot က မဖြေရင်:** Bot run ထားတဲ့ ကွန်ပျူတာ ပိတ်ထားတာ ဖြစ်နိုင်ပါတယ်။ "
            "နောက်မှ ပြန်ကြိုးစားပါ။\n"
            "🛑 **ရပ်ချင်ရင်:** /cancel ပို့ပါ။ အပိုင်းတွေ စာရင်းထဲ ပြန်ရောက်ပါမယ်။"
        ),
        "guide_commands": (
            "⌨️ **Commands**\n\n"
            "🔀 /merge – forward လုပ်ထားတဲ့ အပိုင်းတွေကို ပေါင်းမယ်\n"
            "📋 /list – စောင့်နေတဲ့ အပိုင်းအရေအတွက်\n"
            "🛑 /cancel – ပေါင်းနေတာ ရပ်မယ် (သို့) စာရင်းဖျက်မယ်\n"
            "📊 /status – တန်းစီထဲက အခြေအနေ\n"
            "🌐 /language – ဘာသာစကား ပြောင်းမယ်\n"
            "📖 /help – ဒီလမ်းညွှန်\n"
            "🪪 /myid – သင့် Telegram ID (သုံးခွင့်ရဖို့ admin ကို ပေးပါ)\n\n"
            "💡 စာရိုက်တဲ့နေရာဘေးက ☰ Menu ခလုတ်ကို နှိပ်ရင် ဒီ command တွေကို မြင်ရပါမယ်။"
        ),
        "guide_admin": (
            "👑 **Admin အတွက်**\n\n"
            "➕ Member ထည့်ရန်: သူ့ကို /myid ပို့ခိုင်းပြီး /allow 123456789 ပို့ပါ\n"
            "➖ Member ဖယ်ရန်: /deny 123456789\n"
            "👥 Member စာရင်း: /users\n"
            "⚙️ Setting တွေ (ဖိုင်အရွယ်အစား ကန့်သတ်ချက်၊ မူလဘာသာစကား၊ ခွဲမယ့်အရွယ်အစား) က "
            ".env ဖိုင်ထဲမှာ ရှိပါတယ်။ 🔄 ပြောင်းပြီးရင် bot ကို ပြန်စပါ။"
        ),
    },
}


def t(lang: str, key: str, **kw: object) -> str:
    """Return the text for key in lang (falling back to English), formatted with kw."""
    table = STRINGS.get(lang, STRINGS["en"])
    template = table.get(key, STRINGS["en"][key])
    return template.format(**kw)
