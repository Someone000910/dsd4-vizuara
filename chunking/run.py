import chunk_utils as utils
from chunk_fixed import chunk_strategy_fixed
from chunk_recursive import chunk_strategy_recursive
# Removed: from chunk_structural import chunk_strategy_structural
# Removed: from chunk_semantic import chunk_strategy_semantic
# Removed: from chunk_llm import chunk_strategy_llm 

def main():
    # 1. Load our master document list
    documents = utils.load_documents()
    
    if not documents:
        print("No documents found. Exiting.")
        return
        
    # --- Run and save Strategy 1: Fixed Size (Fastest) ---
    chunks_fixed = chunk_strategy_fixed(documents)
    utils.save_chunks(chunks_fixed, "chunks_fixed.json")
    
    # --- Run and save Strategy 2: Recursive (Second Fastest) ---
    chunks_recursive = chunk_strategy_recursive(documents)
    utils.save_chunks(chunks_recursive, "chunks_recursive.json")
    
    # --- Removed Strategy 3 (Structural) ---
    # --- Removed Strategy 4 (Semantic - requires model loading) ---
    # --- Removed Strategy 5 (LLM - requires API call) ---
    
    print("\n--- Phase 2 Complete ---")
    print(f"Created chunks_fixed.json")
    print(f"Created chunks_recursive.json")
    print(f"Removed chunks_structural.json")
    print(f"Removed chunks_semantic.json")
    print(f"Removed chunks_llm.json")

if __name__ == "__main__":
    main()
