"""
検索表示ユーティリティ
"""


def display_query_info(
    original_query: str, 
    enhanced_query: str, 
    enhancement_enabled: bool,
    model_name: str = None
):
    """クエリ情報表示"""
    print(f"🔍 Original Query: \"{original_query}\"")
    
    if enhancement_enabled:
        print(f"🤖 Enhanced by {model_name}: \"{enhanced_query}\"")
        if original_query != enhanced_query:
            print("✨ Query was enhanced for better search")
    else:
        print("🤖 Query Enhancement: DISABLED")
    
    print()  # 区切り用空行
