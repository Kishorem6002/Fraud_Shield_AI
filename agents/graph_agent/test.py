from graph.builder import GraphBuilder
from graph.repository import GraphRepository
from agents.graph_agent.agent import GraphAgent


def main():

    payment = {
        "sender": "ACC001",
        "receiver": "ACC002",
        "device_id": "DEV001",
        "ip": "192.168.1.10",
        "merchant": "Amazon"
    }

    state = {
        "payment": payment,
        "execution_plan": None,
        "transaction_result": None,
        "graph_result": None,
        "device_result": None,
        "scam_result": None,
        "risk_result": None,
        "alert_result": None,
        "report_result": None,
        "workflow_status": "START"
    }

    # Shared Repository
    repository = GraphRepository()

    # Clear previous graph (optional for testing)
    repository.clear()

    print("=" * 70)
    print("Building Graph...")
    print("=" * 70)

    builder = GraphBuilder()
    builder.build(payment)

    print("=" * 70)
    print("Running Graph Agent...")
    print("=" * 70)

    agent = GraphAgent()
    result = agent.execute(state)

    print("\n")
    print("=" * 70)
    print("Graph Result")
    print("=" * 70)

    print(result["graph_result"])

    print("\n")
    print("=" * 70)
    print("Graph Database")
    print("=" * 70)

    print("\nNodes")

    for node in repository.get_all_nodes():
        print(f"{node.label.value:<10} : {node.id}")

    print("\nRelationships")

    for edge in repository.get_relationships():
        print(f"{edge.source} --{edge.relation.value}--> {edge.target}")


if __name__ == "__main__":
    main()