
from youtube_transcript_api import YouTubeTranscriptApi


def get_transcript(video_id: str, language: str = "en"):
    """
    Retrieve the preferred transcript if available.
    Otherwise, fall back to another available language.

    Returns transcript text and language metadata.
    """

    api = YouTubeTranscriptApi()

    # 1. Discover all available transcripts
    transcript_list = api.list(video_id)

    available_transcripts = list(transcript_list)

    # for index,transcript in enumerate(available_transcripts):
    #     print(f"available_transcrip{index}:{transcript}")

    if not available_transcripts:
        raise ValueError("No transcripts available for this video")

    # 2. Look for the requested language first
    preferred_transcripts = [
        transcript
        for transcript in available_transcripts
        if transcript.language_code.lower() == language.lower()
    ]

    # for index,transcript in enumerate(preferred_transcripts):
    #     print(f"pref_transcrip{index}:{transcript}")

    if preferred_transcripts:

        # Prefer manually created over auto-generated
        selected_transcript = next(
            (
                transcript
                for transcript in preferred_transcripts
                if not transcript.is_generated
            ),
            preferred_transcripts[0]
        )

    else:

        # 3. Requested language unavailable.
        # Prefer any manually created transcript.
        selected_transcript = next(
            (
                transcript
                for transcript in available_transcripts
                if not transcript.is_generated
            ),
            available_transcripts[0]
        )

    print(f"selected:{selected_transcript}")    

    # 4. Fetch the selected transcript
    fetched_transcript = selected_transcript.fetch()

    transcript_text = " ".join(
        snippet.text for snippet in fetched_transcript
    )

    if not transcript_text.strip():
        raise ValueError("Transcript is empty")

    print(
        f"Selected transcript: {selected_transcript.language} "
        f"({selected_transcript.language_code})"
    )

    print(
        f"Auto-generated: {selected_transcript.is_generated}"
    )

    # 5. Return text and metadata
    return {
        "text": transcript_text,
        "language": selected_transcript.language,
        "language_code": selected_transcript.language_code,
        "is_generated": selected_transcript.is_generated
    }


# get_transcript(video_id="6YbRFCAwydo")
