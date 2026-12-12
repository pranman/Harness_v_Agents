"""Two blockers, one shared tool. Runs entirely offline."""

from .controllers import guided, initial, tool
from harness_lab.triage.views import Ticket


TICKET = Ticket("51", (
    "51 tests@1 OK - passed",
    "51 schema@1 ERROR tests@1 field declared twice",
    "51 package@1 ERROR schema@1 missing client",
    "51 docs@1 ERROR - output file too large for remaining drive",
    "51 site@1 ERROR docs@1 no static output",
    "51 schema@2 OK - fixed",
    "51 publish@1 ERROR package@1,site@1 failed to publish",
))


def main():
    print("Offline exercise | Which records do you need next?")
    print(initial(TICKET))
    print('\nA2 can request {"trace":true}. B2 and D2 run it automatically.')
    print(tool(TICKET, {"trace": True}))
    print("D2 |", guided(TICKET, None, []))

    def scripted(question):
        print("\nQuestion for B2 |", question)
        return {"category": "capacity"}

    print("B2 with scripted classification |", guided(TICKET, scripted, []))


if __name__ == "__main__":
    main()
