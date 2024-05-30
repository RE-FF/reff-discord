import disnake
import disnake_paginator
import httpx
from disnake.ext import commands
from multidict import CIMultiDict

from ..bot import REFF


class Translate(commands.Cog):
    def __init__(self, bot: REFF):
        self.bot = bot
        self.session = bot.session

    @commands.group(
        name="translate",
        aliases=["t"],
        help="Translates text to the specified language.",
        invoke_without_command=True,
    )
    async def translate(
        self, ctx: commands.Context, target_language: str, *, text: str | None = None
    ):
        # Check if the target language is valid
        if target_language not in LANGUAGES:
            await ctx.send(f"Invalid target language: {target_language}")
            return

        # Check if the user is replying to a message and no text is provided
        if not text and ctx.message.reference:
            replied_message = await ctx.channel.fetch_message(
                ctx.message.reference.message_id
            )
            text = replied_message.content

        # If no text is provided and no replied message, send an error message
        if not text:
            await ctx.send(
                "Please provide the text to translate or reply to a message."
            )
            return

        translated = await translate(
            lang_source="auto",
            lang_dest=target_language,
            query=text,
            session=self.session,
        )
        if translated:
            source, dest, result = translated
            await ctx.send(
                f"`Translated {LANGUAGES[source]} ({source}) >> {LANGUAGES[dest]} ({dest})`\n\n{result}"
            )
        else:
            await ctx.send("An error occurred during translation")

    @translate.command(
        name="languages",
        aliases=["langs"],
        help="Lists available languages for translation.",
    )
    async def languages(self, ctx: commands.Context):
        languages_list = [
            f"{name} - {lang}" for lang, name in LANGUAGES.items() if lang != "auto"
        ]
        pages = [
            disnake.Embed(
                title="Languages", description="\n".join(languages_list[i : i + 20])
            )
            for i in range(0, len(languages_list), 20)
        ]

        paginator = disnake_paginator.ButtonPaginator(segments=pages)
        await paginator.start(
            disnake_paginator.wrappers.MessageInteractionWrapper(ctx.message)
        )


def setup(bot: REFF):
    bot.add_cog(Translate(bot))


LANGUAGES = CIMultiDict(
    {
        "auto": "Detect language",
        "af": "Afrikaans",
        "sq": "Albanian",
        "am": "Amharic",
        "ar": "Arabic",
        "hy": "Armenian",
        "as": "Assamese",
        "ay": "Aymara",
        "az": "Azerbaijani",
        "bm": "Bambara",
        "eu": "Basque",
        "be": "Belarusian",
        "bn": "Bengali",
        "bho": "Bhojpuri",
        "bs": "Bosnian",
        "bg": "Bulgarian",
        "ca": "Catalan",
        "ceb": "Cebuano",
        "ny": "Chichewa",
        "zh-CN": "Chinese (Simplified)",
        "zh-TW": "Chinese (Traditional)",
        "co": "Corsican",
        "hr": "Croatian",
        "cs": "Czech",
        "da": "Danish",
        "dv": "Dhivehi",
        "doi": "Dogri",
        "nl": "Dutch",
        "en": "English",
        "eo": "Esperanto",
        "et": "Estonian",
        "ee": "Ewe",
        "tl": "Filipino",
        "fi": "Finnish",
        "fr": "French",
        "fy": "Frisian",
        "gl": "Galician",
        "ka": "Georgian",
        "de": "German",
        "el": "Greek",
        "gn": "Guarani",
        "gu": "Gujarati",
        "ht": "Haitian Creole",
        "ha": "Hausa",
        "haw": "Hawaiian",
        "iw": "Hebrew",
        "hi": "Hindi",
        "hmn": "Hmong",
        "hu": "Hungarian",
        "is": "Icelandic",
        "ig": "Igbo",
        "ilo": "Ilocano",
        "id": "Indonesian",
        "ga": "Irish",
        "it": "Italian",
        "ja": "Japanese",
        "jw": "Javanese",
        "kn": "Kannada",
        "kk": "Kazakh",
        "km": "Khmer",
        "rw": "Kinyarwanda",
        "gom": "Konkani",
        "ko": "Korean",
        "kri": "Krio",
        "ku": "Kurdish (Kurmanji)",
        "ckb": "Kurdish (Sorani)",
        "ky": "Kyrgyz",
        "lo": "Lao",
        "la": "Latin",
        "lv": "Latvian",
        "ln": "Lingala",
        "lt": "Lithuanian",
        "lg": "Luganda",
        "lb": "Luxembourgish",
        "mk": "Macedonian",
        "mai": "Maithili",
        "mg": "Malagasy",
        "ms": "Malay",
        "ml": "Malayalam",
        "mt": "Maltese",
        "mi": "Maori",
        "mr": "Marathi",
        "mni-Mtei": "Meiteilon (Manipuri)",
        "lus": "Mizo",
        "mn": "Mongolian",
        "my": "Myanmar (Burmese)",
        "ne": "Nepali",
        "no": "Norwegian",
        "or": "Odia (Oriya)",
        "om": "Oromo",
        "ps": "Pashto",
        "fa": "Persian",
        "pl": "Polish",
        "pt": "Portuguese",
        "pa": "Punjabi",
        "qu": "Quechua",
        "ro": "Romanian",
        "ru": "Russian",
        "sm": "Samoan",
        "sa": "Sanskrit",
        "gd": "Scots Gaelic",
        "nso": "Sepedi",
        "sr": "Serbian",
        "st": "Sesotho",
        "sn": "Shona",
        "sd": "Sindhi",
        "si": "Sinhala",
        "sk": "Slovak",
        "sl": "Slovenian",
        "so": "Somali",
        "es": "Spanish",
        "su": "Sundanese",
        "sw": "Swahili",
        "sv": "Swedish",
        "tg": "Tajik",
        "ta": "Tamil",
        "tt": "Tatar",
        "te": "Telugu",
        "th": "Thai",
        "ti": "Tigrinya",
        "ts": "Tsonga",
        "tr": "Turkish",
        "tk": "Turkmen",
        "ak": "Twi",
        "uk": "Ukrainian",
        "ur": "Urdu",
        "ug": "Uyghur",
        "uz": "Uzbek",
        "vi": "Vietnamese",
        "cy": "Welsh",
        "xh": "Xhosa",
        "yi": "Yiddish",
        "yo": "Yoruba",
        "zu": "Zulu",
    }
)


async def translate(
    lang_source: str,
    lang_dest: str,
    query: str,
    session: httpx.AsyncClient,
) -> tuple[str, str, str] | None:
    url = "https://translate.googleapis.com/translate_a/single"
    params = {
        "client": "gtx",
        "sl": lang_source,
        "tl": lang_dest,
        "dt": "t",
        "dj": "1",
        "ie": "UTF-8",
        "oe": "UTF-8",
        "q": query,
    }
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/65.0.3325.181 Safari/537.36"
        )
    }
    result = await session.get(url, params=params, headers=headers)
    if result.status_code != 200:
        return None

    jsn = result.json()
    translated = "".join(x["trans"] for x in jsn["sentences"])

    if lang_source == "auto":
        lang_source = jsn["src"]

    return lang_source, lang_dest, translated
