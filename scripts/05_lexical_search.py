"""
Script: Recherche Lexicale Traditionnelle (ILIKE)
Compare la recherche lexicale (mots-clés exacts) avec la recherche sémantique
Affiche: temps d'exécution, nombre de résultats, contenu des reviews
"""
import time
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from dotenv import load_dotenv
from colorama import init, Fore, Style

# Initialiser colorama pour les couleurs dans la console
init(autoreset=True)

load_dotenv()

# Configuration base de données
DB_CONFIG = {
    "dbname": os.getenv("DB_NAME", "semantic_reviews"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "host": os.getenv("DB_HOST", "localhost"),
    "port": os.getenv("DB_PORT", "5434"),
}


def lexical_search(conn, query, limit=5):
    """
    Recherche lexicale classique avec ILIKE
    
    Args:
        conn: Connexion PostgreSQL
        query: Texte de recherche (ex: "good battery")
        limit: Nombre de résultats à retourner
    
    Returns:
        tuple: (results, execution_time_ms, count)
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        # Mesurer le temps d'exécution
        start_time = time.time()
        
        # Requête SQL avec ILIKE (case-insensitive)
        sql = """
            SELECT 
                id,
                review_text,
                rating,
                product_name,
                brand,
                price
            FROM reviews
            WHERE review_text ILIKE %s
            ORDER BY rating DESC, id
            LIMIT %s;
        """
        
        # Ajouter % pour wildcard matching
        search_pattern = f"%{query}%"
        
        cur.execute(sql, (search_pattern, limit))
        results = cur.fetchall()
        
        end_time = time.time()
        execution_time_ms = (end_time - start_time) * 1000
        
        # Compter le nombre total de résultats (sans LIMIT)
        cur.execute("""
            SELECT COUNT(*) as total
            FROM reviews
            WHERE review_text ILIKE %s;
        """, (search_pattern,))
        
        total_count = cur.fetchone()['total']
        
        return results, execution_time_ms, total_count


def display_results(query, results, execution_time_ms, total_count):
    """
    Affiche les résultats de manière formatée dans la console
    
    Args:
        query: Texte de recherche
        results: Liste de résultats (dictionnaires)
        execution_time_ms: Temps d'exécution en millisecondes
        total_count: Nombre total de résultats trouvés
    """
    print("\n" + "="*80)
    print(f"{Fore.CYAN}{Style.BRIGHT}🔍 RECHERCHE LEXICALE (ILIKE){Style.RESET_ALL}")
    print("="*80)
    
    print(f"\n📝 Requête : {Fore.YELLOW}\"{query}\"{Style.RESET_ALL}")
    print(f"⏱️  Temps d'exécution : {Fore.GREEN}{execution_time_ms:.2f} ms{Style.RESET_ALL}")
    print(f"📊 Résultats trouvés : {Fore.MAGENTA}{total_count}{Style.RESET_ALL} reviews")
    print(f"📋 Affichage : {Fore.MAGENTA}{len(results)}{Style.RESET_ALL} premiers résultats")
    
    if total_count == 0:
        print(f"\n{Fore.RED}❌ Aucun résultat trouvé{Style.RESET_ALL}")
        print(f"{Fore.YELLOW}💡 La recherche lexicale nécessite une correspondance exacte des mots.{Style.RESET_ALL}")
        return
    
    print("\n" + "-"*80)
    
    for idx, result in enumerate(results, 1):
        print(f"\n{Fore.CYAN}{Style.BRIGHT}[{idx}] Review ID: {result['id']}{Style.RESET_ALL}")
        
        # Rating avec étoiles
        rating_stars = "⭐" * (result['rating'] or 0)
        print(f"    {'Rating:':<12} {Fore.YELLOW}{rating_stars} ({result['rating']}/5){Style.RESET_ALL}")
        
        # Produit et marque
        if result['product_name']:
            print(f"    {'Produit:':<12} {result['product_name'][:60]}")
        if result['brand']:
            print(f"    {'Marque:':<12} {result['brand']}")
        if result['price']:
            print(f"    {'Prix:':<12} ${result['price']:.2f}")
        
        # Texte de la review (avec highlight du terme recherché)
        review_text = result['review_text']
        
        # Limiter à 300 caractères pour l'affichage
        if len(review_text) > 300:
            review_text = review_text[:300] + "..."
        
        print(f"    {'Review:':<12} {Style.DIM}{review_text}{Style.RESET_ALL}")
        
        if idx < len(results):
            print(f"    {'-'*76}")


def compare_with_exact_match(conn, query):
    """
    Compare ILIKE avec correspondance exacte (=)
    """
    print(f"\n{Fore.CYAN}📊 Comparaison avec correspondance EXACTE{Style.RESET_ALL}")
    
    with conn.cursor() as cur:
        # Recherche exacte
        cur.execute("""
            SELECT COUNT(*) FROM reviews WHERE review_text = %s;
        """, (query,))
        exact_count = cur.fetchone()[0]
        
        # Recherche ILIKE
        cur.execute("""
            SELECT COUNT(*) FROM reviews WHERE review_text ILIKE %s;
        """, (f"%{query}%",))
        ilike_count = cur.fetchone()[0]
    
    print(f"  • Correspondance exacte (=)    : {exact_count} résultats")
    print(f"  • Correspondance partielle (ILIKE) : {ilike_count} résultats")


def test_multiple_queries(conn):
    """
    Teste plusieurs requêtes types pour démontrer les limites
    """
    test_queries = [
        "good battery life",
        "battery",
        "excellent",
        "camera quality",
        "screen broke",
        "fast performance",
        "lasts all day",  # Synonyme de "good battery" mais pas détecté !
    ]
    
    print("\n" + "="*80)
    print(f"{Fore.CYAN}{Style.BRIGHT}🧪 TEST DE PLUSIEURS REQUÊTES{Style.RESET_ALL}")
    print("="*80)
    
    results_summary = []
    
    for query in test_queries:
        results, exec_time, total_count = lexical_search(conn, query, limit=1)
        results_summary.append({
            'query': query,
            'count': total_count,
            'time': exec_time
        })
    
    # Afficher tableau récapitulatif
    print(f"\n{'Requête':<25} | {'Résultats':>10} | {'Temps (ms)':>12}")
    print("-" * 52)
    
    for item in results_summary:
        count_color = Fore.GREEN if item['count'] > 0 else Fore.RED
        print(f"{item['query']:<25} | {count_color}{item['count']:>10}{Style.RESET_ALL} | {item['time']:>11.2f}ms")


def main():
    """
    Programme principal - Interface interactive de recherche lexicale
    """
    print(f"\n{Fore.CYAN}{Style.BRIGHT}╔════════════════════════════════════════════════════════════╗")
    print(f"║  Recherche Lexicale Traditionnelle (PostgreSQL ILIKE)     ║")
    print(f"╚════════════════════════════════════════════════════════════╝{Style.RESET_ALL}\n")
    
    # Connexion à la base de données
    try:
        print(f"🔌 Connexion à PostgreSQL ({DB_CONFIG['host']}:{DB_CONFIG['port']})...")
        conn = psycopg2.connect(**DB_CONFIG)
        print(f"{Fore.GREEN}✅ Connexion réussie{Style.RESET_ALL}\n")
    except Exception as e:
        print(f"{Fore.RED}❌ Erreur de connexion: {e}{Style.RESET_ALL}")
        print("\nVérifiez que:")
        print("  1. Docker est lancé: docker-compose up -d")
        print("  2. La base contient des données: python 02_embeddings.py")
        return
    
    try:
        # Vérifier qu'il y a des données
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM reviews;")
            total_reviews = cur.fetchone()[0]
            print(f"📚 Base de données : {Fore.CYAN}{total_reviews}{Style.RESET_ALL} reviews disponibles\n")
            
            if total_reviews == 0:
                print(f"{Fore.RED}❌ Aucune review dans la base !{Style.RESET_ALL}")
                print("Exécutez d'abord: python 02_embeddings.py")
                return
        
        # Mode interactif
        while True:
            print("\n" + "─"*60)
            print(f"{Fore.YELLOW}Options :{Style.RESET_ALL}")
            print("  1. Recherche personnalisée")
            print("  2. Test avec requêtes prédéfinies")
            print("  3. Comparer avec correspondance exacte")
            print("  4. Quitter")
            
            choice = input(f"\n{Fore.CYAN}Votre choix (1-4) : {Style.RESET_ALL}").strip()
            
            if choice == "1":
                # Recherche personnalisée
                query = input(f"\n{Fore.YELLOW}Entrez votre recherche : {Style.RESET_ALL}").strip()
                
                if not query:
                    print(f"{Fore.RED}❌ Requête vide !{Style.RESET_ALL}")
                    continue
                
                limit = input(f"{Fore.YELLOW}Nombre de résultats à afficher (défaut: 5) : {Style.RESET_ALL}").strip()
                limit = int(limit) if limit.isdigit() else 5
                
                # Exécuter la recherche
                results, exec_time, total_count = lexical_search(conn, query, limit)
                
                # Afficher les résultats
                display_results(query, results, exec_time, total_count)
                
                # Suggestion de comparer avec sémantique
                if total_count == 0:
                    print(f"\n{Fore.YELLOW}💡 Conseil : Essayez la recherche sémantique (python 03_search.py){Style.RESET_ALL}")
            
            elif choice == "2":
                # Test avec requêtes prédéfinies
                test_multiple_queries(conn)
            
            elif choice == "3":
                # Comparer exact vs ILIKE
                query = input(f"\n{Fore.YELLOW}Entrez le texte à chercher : {Style.RESET_ALL}").strip()
                if query:
                    compare_with_exact_match(conn, query)
            
            elif choice == "4":
                # Quitter
                print(f"\n{Fore.GREEN}👋 Au revoir !{Style.RESET_ALL}\n")
                break
            
            else:
                print(f"{Fore.RED}❌ Choix invalide{Style.RESET_ALL}")
    
    finally:
        conn.close()


if __name__ == "__main__":
    main()