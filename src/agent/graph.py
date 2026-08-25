import logging
from langgraph.graph import StateGraph, START, END
from src.agent.state import JobDiscoveryState
from src.agent.supervisor import supervisor_router_node, responder_node
from src.agent.workers.ingestion_worker import parallel_ingestion_node
from src.agent.workers.barrier_worker import ingestion_barrier_node
from src.agent.workers.evaluation_worker import parallel_evaluation_node
from src.agent.workers.storage_worker import storage_and_sync_node

logger = logging.getLogger("app.graph")

def build_job_discovery_graph():
    """
    Constructs the compiled LangGraph workflow:
    START -> Supervisor -> Parallel Ingestion -> Ingestion Barrier -> Parallel Evaluation -> Storage & Sync -> Responder -> END
    """
    workflow = StateGraph(JobDiscoveryState)
    
    # Add Nodes
    workflow.add_node("supervisor", supervisor_router_node)
    workflow.add_node("parallel_ingestion", parallel_ingestion_node)
    workflow.add_node("ingestion_barrier", ingestion_barrier_node)
    workflow.add_node("parallel_evaluation", parallel_evaluation_node)
    workflow.add_node("storage_and_sync", storage_and_sync_node)
    workflow.add_node("responder", responder_node)
    
    # Add Edges
    workflow.add_edge(START, "supervisor")
    workflow.add_edge("supervisor", "parallel_ingestion")
    workflow.add_edge("parallel_ingestion", "ingestion_barrier")
    workflow.add_edge("ingestion_barrier", "parallel_evaluation")
    workflow.add_edge("parallel_evaluation", "storage_and_sync")
    workflow.add_edge("storage_and_sync", "responder")
    workflow.add_edge("responder", END)
    
    app = workflow.compile()
    logger.info("LangGraph Job Discovery Graph compiled successfully.")
    return app

# Singleton compiled instance
job_discovery_agent = build_job_discovery_graph()
