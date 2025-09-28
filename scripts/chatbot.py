#!/usr/bin/env python3
"""
A simple, interactive chatbot script for G-SIA.

This script provides a clean, user-friendly command-line interface
to interact with the G-SIA system.
"""

import sys
from pathlib import Path
from pprint import pprint

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from g_sia.graph.orchestrator import GSIAOrchestrator


def main():
    """
    Main function to run the interactive chatbot session.
    """
    print("🚀 Initializing G-SIA Chatbot...")
    print("=" * 40)

    try:
        orchestrator = GSIAOrchestrator(enable_sql=True)
        readiness = orchestrator.check_system_readiness()

        if not readiness.get('system_ready'):
            print("⚠️  Warning: The system is not fully ready.")
            for component, ready in readiness.items():
                if component != "system_ready" and not ready:
                    print(f"  - Component '{component}' is not available.")
            print("Chatbot may have limited functionality.")
        
        print("\n✅ G-SIA Chatbot is ready.")
        print("Type your query or 'quit' to exit.")
        print("=" * 40)

    except Exception as e:
        print(f"❌ Critical error during initialization: {e}")
        print("Exiting chatbot.")
        return

    while True:
        try:
            query = input("You: ").strip()

            if not query:
                continue

            if query.lower() in ['quit', 'exit']:
                print("👋 Goodbye!")
                break

            print("\nThinking...")
            result = orchestrator.process_query(query)
            
            print("\nG-SIA Response:")
            print("-" * 20)
            pprint(result)
            print("-" * 20)
            print()

        except KeyboardInterrupt:
            print("\n\n👋 Session interrupted. Goodbye!")
            break
        except Exception as e:
            print(f"\n❌ An error occurred: {e}")
            print("Please try again.")


if __name__ == "__main__":
    main()
