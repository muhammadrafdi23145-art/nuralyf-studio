from typing import TypedDict, List, Optional, Any

class AgentState(TypedDict):
    query: str
    route: Optional[str]                  # "rag", "sql", atau "both"
    rag_context: Optional[str]
    sql_query: Optional[str]
    sql_result: Optional[List[dict]]
    eval_status: Optional[str]            # "PASS" atau "RETRY"
    eval_feedback: Optional[str]
    retry_count: int
    max_retries: int
    final_answer: Optional[str]
    sources: List[str]
    error: Optional[str]
    eda_summary: Optional[str]
    web_context: Optional[str]
    chat_history: Optional[List[dict]]