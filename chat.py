"""Terminal chat with the disputes agent. A line starting with / is an operator command, never member speech."""
import argparse, json, os, sys
from agent.client import AnthropicClient
from agent.core import DisputesAgent, stamp
from agent.kit import KitError, SetupError, load_setup, load_systems, load_tools
from agent.tools import tools_for, unswitched

HERE = os.path.dirname(os.path.abspath(__file__))
COMMANDS = "/time <YYYY-MM-DDTHH:MM>, /log (mock audit log), /out (texts, emails, handoffs), /save <file.md>, /quit"
NEEDS = {"/time": "an ISO time like YYYY-MM-DDTHH:MM", "/save": "a file name it can write, like run1.md"}
EPILOG = (f"Chat commands (for the operator, never sent to the model): {COMMANDS}. /exit or Ctrl-D also quits.\n"
          "The model call needs ANTHROPIC_API_KEY set, or a login with `ant auth login`.")

def ask(prompt):  # one typed line; None at Ctrl-D or Ctrl-C, which end the chat the way /quit does
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return None

def lines(script):  # (text, from_script) pairs; a script skips blank and # lines
    if script:
        with open(script, encoding="utf-8") as f:
            return [(s, True) for s in map(str.strip, f) if s and not s.startswith("#")]
    return ((text, False) for text in iter(lambda: ask("member> "), None))

def command(text, agent, systems):  # runs one operator command; a ValueError carries the operator's message
    name, arg = (text.split(None, 1) + [""])[:2]
    if name not in ("/time", "/log", "/out", "/save"):
        raise ValueError(f"unknown command {name}; known commands: {COMMANDS}")
    try:
        if name == "/time":
            systems.set_now(arg)
            print("clock:", systems.now.isoformat())
            agent.transcript.append(f"*[clock set to {stamp(systems.now)}]*")
        elif name == "/save":
            agent.save(arg)
            print("saved", arg)
        else:
            out = {"texts": systems.texts, "emails": systems.emails, "handoffs": systems.handoffs}
            print(json.dumps(systems.audit_log if name == "/log" else out, indent=2, ensure_ascii=False))
    except (ValueError, OverflowError, OSError):  # an empty argument fails here too
        raise ValueError(f"{name} needs {NEEDS[name]}" + (f", not {arg}" if arg else "")) from None

def main(argv=None, client=None):
    p = argparse.ArgumentParser(description=__doc__, epilog=EPILOG,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kit", default=HERE, help="folder holding mock/ and data/ (default: this folder)")
    p.add_argument("--setup", default=os.path.join(HERE, "setup", "copperline.json"),
                   help="credit union setup JSON (default: %(default)s)")
    p.add_argument("--phone", help="last 4 digits of the calling phone (asked if missing)")
    p.add_argument("--now", help="start the mock clock at this ISO time")
    p.add_argument("--script", help="file of member lines and /commands to replay")
    args = p.parse_args(argv)
    try:
        systems, kit_tools = load_systems(args.kit), load_tools(args.kit)
        setup, script = load_setup(args.setup, kit_tools), lines(args.script)
    except (SetupError, KitError, OSError) as e:  # OSError: the --script file
        print("error:", f"cannot read --script: {e}" if isinstance(e, OSError) else e, file=sys.stderr)
        return 1
    try:
        if args.now:
            systems.set_now(args.now)
    except (ValueError, OverflowError) as e:
        print(f"error: --now {args.now} is not an ISO time ({e})", file=sys.stderr)
        return 1
    try:
        client = client or AnthropicClient()
    except ImportError:
        print("The anthropic package is missing. Run: pip install -U anthropic", file=sys.stderr)
        return 1
    if unswitched(kit_tools):
        print("note: not offered (no behaviors switch):", ", ".join(unswitched(kit_tools)), file=sys.stderr)
    phone = args.phone or ask("Which phone is calling? (last 4 digits): ")
    if phone is None:
        return 0
    agent = DisputesAgent(systems, setup, phone, client, tools_for(setup, kit_tools))
    for text, from_script in script:
        if text in ("/quit", "/exit"):
            break
        if text.startswith("/"):
            try:
                command(text, agent, systems)
            except ValueError as e:  # an operator typo never ends the chat or reaches the model
                print(f"error: {e}", file=sys.stderr)
        elif text:
            if from_script:
                print("member>", text)
            try:  # a failed model call still gives one reply, the fallback line
                reply = agent.turn(text)
            except Exception as e:  # a bug inside a turn: report it and go on, so /save still works
                print(f"error: turn failed: {type(e).__name__}", file=sys.stderr)
                reply = agent.recover(e)
            print("agent>", reply)
            if agent.model_error:
                print(f"error: model call failed: {agent.model_error}", file=sys.stderr)
    return 0

if __name__ == "__main__":
    sys.exit(main())
