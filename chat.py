"""Terminal chat with the disputes agent. Commands: /time <ISO>, /log, /out, /save <file.md>, /quit."""
import argparse, itertools, json, os, sys
from agent.client import AnthropicClient
from agent.core import DisputesAgent
from agent.kit import KitError, SetupError, load_setup, load_systems, load_tools

HERE = os.path.dirname(os.path.abspath(__file__))

def lines(script):  # (text, from_script) pairs; a script skips blank and # lines
    if script:
        with open(script, encoding="utf-8") as f:
            return [(s, True) for s in map(str.strip, f) if s and not s.startswith("#")]
    return ((input("member> ").strip(), False) for _ in itertools.count())

def main(argv=None, client=None):
    p = argparse.ArgumentParser(description="Card disputes agent, terminal chat.")
    p.add_argument("--kit", default=HERE, help="folder holding mock/ and data/ (default: this folder)")
    p.add_argument("--setup", default=os.path.join(HERE, "setup", "copperline.json"), help="credit union setup JSON")
    p.add_argument("--phone", help="last 4 digits of the calling phone (asked if missing)")
    p.add_argument("--now", help="start the mock clock at this ISO time")
    p.add_argument("--script", help="file of member lines and /commands to replay")
    args = p.parse_args(argv)
    try:
        setup = load_setup(args.setup)
        systems = load_systems(args.kit, args.now)
        tools = load_tools(args.kit)  # the one place the offered tool list is built
        client = client or AnthropicClient()
    except (SetupError, KitError) as e:
        print(e, file=sys.stderr)
        return 1
    except ImportError:
        print("The anthropic package is missing. Run: pip install -U anthropic", file=sys.stderr)
        return 1
    phone = args.phone or input("Which phone is calling? (last 4 digits): ").strip()
    agent = DisputesAgent(systems, setup, phone, client, tools)
    for text, from_script in lines(args.script):
        if text in ("/quit", "/exit"):
            break
        elif text.startswith("/time "):
            systems.set_now(text.split(" ", 1)[1])
            print("clock:", systems.now.isoformat())
        elif text == "/log":
            print(json.dumps(systems.audit_log, indent=2, ensure_ascii=False))
        elif text == "/out":
            print(json.dumps({"texts": systems.texts, "emails": systems.emails, "handoffs": systems.handoffs}, indent=2, ensure_ascii=False))
        elif text.startswith("/save "):
            agent.save(text.split(" ", 1)[1])
            print("saved", text.split(" ", 1)[1])
        elif text:
            if from_script:
                print("member>", text)
            try:
                print("agent>", agent.turn(text))
            except Exception as e:
                print(f"error: {e}", file=sys.stderr)
    return 0

if __name__ == "__main__":
    sys.exit(main())
