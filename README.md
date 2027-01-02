![design-channel-finder](docs/images/banner.webp)

English | [Русский](README.ru.md)

**design-channel-finder is a small Windows app that finds YouTube channels by your phrases and puts them in a table with their public work email.** It's for freelance designers who make thumbnails, channel covers and banners and look for new clients themselves.

<img src="docs/images/screenshot-en.png" width="700" alt="A search in Channel Finder">

## What it does

- **Searches by your phrases.** You write what your clients make videos about, one phrase per line.
- **Keeps only the channels you need.** Filters: subscribers, videos per month without Shorts, language and country.
- **Takes only real emails.** The address has to be written in the channel description. The app never guesses one.
- **Marks agencies.** You see at once when a letter will reach a manager and not the author.
- **Looks at recommended channels.** Authors show other channels on their page, and the app checks those too.
- **Doesn't repeat itself.** It skips everyone in your table and in your lists of people you've already written to.
- **Four languages.** English, Polish, Ukrainian and Russian. The app opens in your Windows language, and you can change it in the settings.

## How to start

You need Windows, [Python 3.9 or newer](https://www.python.org/downloads/) and a free YouTube API key. When you install Python, tick **Add python.exe to PATH**.

1. Press **Code → Download ZIP** on this page and unpack it to any folder.
2. Run `Start_Channel_Finder.bat`. The first start takes about a minute.
3. Press **⚙** and paste your key.
4. Go back and press the yellow button. The app will try the example phrases.

The table is saved to `results/channels.xlsx`. Keep it closed in Excel while the search is running.

Windows may warn you about a file from the internet. The file is short, so you can open it in Notepad and see what it does before you run it.

## How to get a key

It's free. All you need is a Google account.

1. Open [Google Cloud Console](https://console.cloud.google.com/) and create a project.
2. Find [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) and press **Enable**.
3. Go to **APIs & Services → Credentials → Create credentials → API key**.
4. In the key's settings, allow only YouTube Data API v3 and save.

Don't show the key to anyone. If it gets out, delete it on the same page and create a new one.

## Make it yours

**Phrases.** Put your own file into the `phrases` folder and choose it in ⚙. A TXT file has one phrase per line. A CSV file can also have a language and a topic, like [`phrases/example.csv`](phrases/example.csv):

```
phrase;lang;topic
budget travel tips;en;travel
```

Phrases that sound like a video title work better than single words.

**People you've already written to.** Put any Excel, CSV or TXT file with their emails or channel links into the `already-contacted` folder. The app reads every file there.

## Privacy

The app has no server and no statistics. It only talks to the YouTube API.

| Folder | What's inside |
|---|---|
| `data` | Your API key and progress |
| `results` | The table with channels |
| `already-contacted` | Your lists |

All of this stays on your computer. Git ignores these folders and your own phrases, so they won't get into a repository by accident.

## Good to know

- **The app finds people but doesn't write to them.** An email in a channel description is still somebody's personal data. Many countries, including those in the EU, limit advertising emails without consent, so check the rules where you and your client live. Write one personal letter, not a mass mailing, and don't write again if you're asked not to.
- **100 searches a day.** This is YouTube's limit, and one phrase uses one search. Recommended channels don't use searches. The app stops by itself and goes on from the same place the next day.
- **One person, one project.** YouTube's rules don't allow extra projects or keys just to get around the limit.
- **Data gets old.** YouTube's rules allow keeping data from its API for up to 30 days. After that, delete old rows or check them again.
- The language is worked out from the channel description, so sometimes it's wrong.
- Some authors hide their email behind a button on YouTube. The app doesn't see those.

## If something goes wrong

| What you see | What to do |
|---|---|
| Python is not installed | Install it and tick **Add python.exe to PATH**. If it's already installed, run the installer again and choose **Modify** |
| The API key doesn't work | Copy it again in full, without spaces |
| YouTube Data API v3 isn't enabled | Do step 2 of [How to get a key](#how-to-get-a-key) and wait a couple of minutes |
| Nothing is found | Lower the number of subscribers or videos in the filters and add more languages |
| The table is open in another program | Close it in Excel. Nothing is lost |

For developers: `python -m unittest discover tests` checks the search without a key and without the internet.

## Who made this

I'm [whoismoonchek](https://github.com/whoismoonchek), a graphic designer. I built this app with the help of AI, so I could spend less time looking for clients and more time designing.

This is an unofficial project. It isn't made or approved by YouTube or Google. YouTube is a trademark of Google LLC.

## More of my tools

Small free tools for designers. You can find all of them on [my profile](https://github.com/whoismoonchek).

| | Project | What it does |
|---|---|---|
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/design-jobs-radar.png" width="40" alt=""> | **[design-jobs-radar](https://github.com/whoismoonchek/design-jobs-radar)** | Telegram bot: finds fresh graphic design jobs in Poland and compares them with your skills |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/design-trends-radar.png" width="40" alt=""> | **[design-trends-radar](https://github.com/whoismoonchek/design-trends-radar)** | Telegram bot: sums up the design week |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/design-channel-finder.png" width="40" alt=""> | **[design-channel-finder](https://github.com/whoismoonchek/design-channel-finder)** | Windows app: finds YouTube channels that may need a designer, with their work email |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/clienttime.png" width="40" alt=""> | **[clienttime](https://github.com/whoismoonchek/clienttime)** | Windows app: shows what time it is for each of your clients |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/chat-folders-for-gemini.png" width="40" alt=""> | **[chat-folders-for-gemini](https://github.com/whoismoonchek/chat-folders-for-gemini)** | Firefox extension: folders for your Gemini chats |

[MIT license](LICENSE)
