# Quick check: is the ANTHROPIC_API_KEY valid and working?
#
# The key lives in the ROOT .env (/Users/admin/Desktop/ai/.env), not this
# project's .env, so we load that file explicitly by path.
#
# This makes ONE tiny, cheap call to Claude and reports exactly what happened:
#   - key works        -> prints Claude's reply + token usage
#   - key is invalid    -> AuthenticationError
#   - no model access   -> PermissionDeniedError
#   - no credits / rate -> RateLimitError
#
# RUN
# uv run src/07rag_langchain/utils/06_test_anthropic_key.py

from pathlib import Path

import anthropic
from dotenv import load_dotenv

# The root .env is two levels up from the project folder:
# .../07rag_langchain/src/07rag_langchain/utils/this_file.py  -> parents[4] = .../ai
ROOT_ENV = Path(__file__).resolve().parents[4] / ".env"
load_dotenv(ROOT_ENV)

# Cheapest model — we only want to confirm the key round-trips.
MODEL = "claude-haiku-5-5"


def main():
    # anthropic.Anthropic() reads ANTHROPIC_API_KEY from the environment.
    client = anthropic.Anthropic()

    try:
        response = client.messages.create(
            model=MODEL,
            max_tokens=20,
            messages=[{"role": "user", "content": "Reply with exactly: pong"}],
        )
    except anthropic.AuthenticationError:
        print("❌ KEY INVALID — the API key was rejected (401). Check the key value.")
        return
    except anthropic.PermissionDeniedError:
        print(f"⚠️  Key is valid, but it has NO ACCESS to {MODEL} (403).")
        return
    except anthropic.RateLimitError:
        print("⚠️  Key is valid, but rate-limited or out of credits (429).")
        return
    except anthropic.APIStatusError as e:
        print(f"⚠️  Key reached the API but got an error: {e.status_code} — {e.message}")
        return

    # Success — pull the text out of the response blocks.
    reply = "".join(b.text for b in response.content if b.type == "text")
    print("✅ KEY WORKS")
    print(f"   Model:   {response.model}")
    print(f"   Reply:   {reply.strip()}")
    print(f"   Tokens:  in={response.usage.input_tokens}, out={response.usage.output_tokens}")


if __name__ == "__main__":
    main()
