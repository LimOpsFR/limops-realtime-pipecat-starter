"""A restaurant receptionist that speaks through the LimOps Realtime API.

Run it with ``uv run bot.py``, then open http://localhost:7860/client.
"""

import os
from datetime import date

from dotenv import load_dotenv
from loguru import logger
from pipecat.frames.frames import TTSSpeakFrame
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineWorker, ProcessorUnusablePolicy
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.llm_service import FunctionCallParams
from pipecat.services.openai.realtime.events import (
    AudioConfiguration,
    AudioInput,
    AudioOutput,
    InputAudioTranscription,
    SessionProperties,
)
from pipecat.workers.runner import WorkerRunner
from pipecat_limops import LimOpsRealtimeLLMService

load_dotenv(override=True)

# The language of the conversation, and a greeting in that language
LANGUAGE = "en"
GREETING = "Blue Harbor, hello! How can I help you?"

INSTRUCTIONS = """\
You answer the phone for Blue Harbor, a seafood restaurant. Today is {today}.

- Keep your replies to one or two short sentences, and ask one question at a time.
- To book a table, you need the date, the time, the number of guests and a name.
- Repeat these details and wait for the caller to confirm before you book.
- Only say that a table is booked once the tool has confirmed it.
- If you don't know something, say so.
"""


async def get_opening_hours(params: FunctionCallParams):
    """Get the opening hours of the restaurant."""
    await params.result_callback("Every day, 12:00 to 14:30 and 19:00 to 22:30.")


async def book_table(params: FunctionCallParams, day: str, time: str, guests: int, name: str):
    """Book a table, once the caller has confirmed the details.

    Args:
        day: The date, as YYYY-MM-DD.
        time: The time, as HH:MM.
        guests: The number of guests.
        name: The name for the booking.
    """
    logger.info(f"Booking a table: {guests} guests on {day} at {time}")
    # Call your booking system here
    await params.result_callback(
        f"Booked: {guests} guests on {day} at {time}, under the name {name}."
    )


async def bot(runner_args: RunnerArguments):
    """Run one conversation. The Pipecat runner calls this for each client."""
    transport = await create_transport(runner_args)

    # LimOps detects turns, transcribes the caller, runs the model and speaks, so the
    # pipeline needs no STT, TTS or VAD.
    llm = LimOpsRealtimeLLMService(
        api_key=os.environ["LIMOPS_API_KEY"],
        settings=LimOpsRealtimeLLMService.Settings(
            system_instruction=INSTRUCTIONS.format(today=f"{date.today():%A, %B %d, %Y}"),
            session_properties=SessionProperties(
                audio=AudioConfiguration(
                    input=AudioInput(transcription=InputAudioTranscription(language=LANGUAGE)),
                    output=AudioOutput(voice="limops"),
                )
            ),
        ),
    )

    context = LLMContext(tools=[get_opening_hours, book_table])
    user_aggregator, assistant_aggregator = LLMContextAggregatorPair(context)

    worker = PipelineWorker(
        Pipeline(
            [transport.input(), user_aggregator, llm, transport.output(), assistant_aggregator]
        ),
        # End the call if the LimOps session does
        processor_unusable_policy=ProcessorUnusablePolicy.END,
    )

    runner = WorkerRunner(handle_sigint=runner_args.handle_sigint)
    await runner.add_workers(worker)

    @worker.rtvi.event_handler("on_client_ready")
    async def on_client_ready(rtvi):
        # Spoken as written. To let the model choose its words instead, add a message such as
        # {"role": "developer", "content": "Greet the caller."} to the context and queue an
        # LLMRunFrame.
        await worker.queue_frame(TTSSpeakFrame(GREETING))

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        await runner.cancel()

    await runner.run()


if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
