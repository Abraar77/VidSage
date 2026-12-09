from youtube_transcript_api import YouTubeTranscriptApi

api = YouTubeTranscriptApi()

video_id = input("Enter video ID: ")

transcript_list = api.list(video_id)
transcript_list.tr

for transcript in transcript_list:
    print("\nLanguage:", transcript.language)
    print("Language code:", transcript.language_code)
    print("Generated:", transcript.is_generated)
    print("Translatable:", transcript.is_translatable)

    if transcript.is_translatable:
        for language in transcript.translation_languages:
            print(language.language, "-", language.language_code)