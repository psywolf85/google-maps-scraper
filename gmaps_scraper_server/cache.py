"""
Cache module for google-maps-scraper.
Provides TTL-based result caching to reduce redundant API calls.
"""

import hashlib
import pickle
from datetime import datetime, timedelta
from pathlib import Path


class ResultCache:
    """Simple file-based result cache with TTL expiration."""
    
    def __init__(self, cache_dir: str = "/app/cache", ttl_hours: int = 1):
        """
        Initialize cache.
        
        Args:
            cache_dir: Directory to store cache files
            ttl_hours: Time-to-live for cached results in hours
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(hours=ttl_hours)
    
    def _get_cache_key(self, query: str, lang: str, max_places: int) -> str:
        """Generate deterministic cache key from parameters."""
        key_str = f"{query}:{lang}:{max_places}"
        return hashlib.md5(key_str.encode()).hexdigest()
    
    def get(self, query: str, lang: str, max_places: int) -> list:
        """
        Get cached result if valid and not expired.
        
        Args:
            query: Search query
            lang: Language code
            max_places: Maximum number of places
            
        Returns:
            Cached results if valid, None otherwise
        """
        key = self._get_cache_key(query, lang, max_places)
        cache_file = self.cache_dir / f"{key}.pkl"
        
        if not cache_file.exists():
            return None
        
        try:
            with open(cache_file, 'rb') as f:
                cached_data = pickle.load(f)
            
            # Check TTL
            cache_time = datetime.fromisoformat(cached_data['timestamp'])
            if datetime.utcnow() - cache_time < self.ttl:
                return cached_data['results']
            else:
                # Expired - remove cache
                cache_file.unlink()
                return None
        except Exception as e:
            print(f"[cache] Read error: {e}")
            return None
    
    def set(self, query: str, lang: str, max_places: int, results: list):
        """
        Store result in cache.
        
        Args:
            query: Search query
            lang: Language code
            max_places: Maximum number of places
            results: Scraped results to cache
        """
        key = self._get_cache_key(query, lang, max_places)
        cache_file = self.cache_dir / f"{key}.pkl"
        
        cached_data = {
            'timestamp': datetime.utcnow().isoformat(),
            'query': query,
            'lang': lang,
            'max_places': max_places,
            'results': results
        }
        
        with open(cache_file, 'wb') as f:
            pickle.dump(cached_data, f)
    
    def clear_expired(self):
        """Clean up expired cache files."""
        for cache_file in self.cache_dir.glob('*.pkl'):
            try:
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                cache_time = datetime.fromisoformat(cached_data['timestamp'])
                if datetime.utcnow() - cache_time >= self.ttl:
                    cache_file.unlink()
                    print(f"[cache] Removed expired: {cache_file.name}")
            except Exception:
                pass
