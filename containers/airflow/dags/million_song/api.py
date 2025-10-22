"""FastAPI application for querying Million Song data."""
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

try:
    from fastapi import FastAPI, HTTPException, Query
    from fastapi.responses import JSONResponse
    from pydantic import BaseModel, Field
    import duckdb
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    FastAPI = None
    BaseModel = object
    Field = None

import logging

logger = logging.getLogger(__name__)

# API Models
if FASTAPI_AVAILABLE:
    class Song(BaseModel):
        """Song model."""
        song_sk: int
        song_id: str
        title: str
        release: Optional[str] = None
        year: Optional[int] = None
        duration: Optional[float] = None
        tempo: Optional[float] = None
        key: Optional[int] = None
        mode: Optional[int] = None
        loudness: Optional[float] = None

    class Artist(BaseModel):
        """Artist model."""
        artist_sk: int
        artist_id: str
        name: str
        location: Optional[str] = None
        longitude: Optional[float] = None
        latitude: Optional[float] = None

    class PlayStat(BaseModel):
        """Play statistics model."""
        song_title: str
        artist_name: str
        total_plays: int

    class HealthResponse(BaseModel):
        """Health check response."""
        status: str
        timestamp: str
        database_connected: bool
        tables_count: int

# Initialize FastAPI app
if FASTAPI_AVAILABLE:
    app = FastAPI(
        title="Million Song API",
        description="REST API for querying Million Song Dataset",
        version="1.0.0",
        docs_url="/docs",
        redoc_url="/redoc"
    )

    # Database connection
    DB_PATH = Path(__file__).parent.parent.parent.parent / "data" / "million_song.db"

    def get_db_connection():
        """Get database connection."""
        try:
            conn = duckdb.connect(str(DB_PATH), read_only=True)
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise HTTPException(status_code=500, detail="Database connection failed")

    @app.get("/", tags=["Root"])
    async def root():
        """Root endpoint."""
        return {
            "message": "Million Song API",
            "version": "1.0.0",
            "docs": "/docs",
            "health": "/health"
        }

    @app.get("/health", response_model=HealthResponse, tags=["Health"])
    async def health_check():
        """Health check endpoint."""
        try:
            conn = get_db_connection()
            result = conn.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'main'").fetchone()
            tables_count = result[0] if result else 0
            conn.close()
            
            return HealthResponse(
                status="healthy",
                timestamp=datetime.now().isoformat(),
                database_connected=True,
                tables_count=tables_count
            )
        except Exception as e:
            return HealthResponse(
                status="unhealthy",
                timestamp=datetime.now().isoformat(),
                database_connected=False,
                tables_count=0
            )

    @app.get("/songs", response_model=list[Song], tags=["Songs"])
    async def get_songs(
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0),
        year: Optional[int] = Query(None, ge=1900, le=2025)
    ):
        """
        Get list of songs.
        
        Args:
            limit: Maximum number of songs to return (1-100).
            offset: Number of songs to skip.
            year: Filter by release year.
        """
        conn = get_db_connection()
        
        query = "SELECT * FROM dim_songs"
        params = []
        
        if year:
            query += " WHERE year = ?"
            params.append(year)
        
        query += " LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        try:
            result = conn.execute(query, params).fetchall()
            songs = [
                Song(
                    song_sk=row[0],
                    song_id=row[1],
                    title=row[2],
                    release=row[3],
                    year=row[4],
                    duration=row[5],
                    tempo=row[6],
                    key=row[7],
                    mode=row[8],
                    loudness=row[9]
                )
                for row in result
            ]
            conn.close()
            return songs
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/songs/{song_id}", response_model=Song, tags=["Songs"])
    async def get_song(song_id: str):
        """Get specific song by ID."""
        conn = get_db_connection()
        
        try:
            result = conn.execute(
                "SELECT * FROM dim_songs WHERE song_id = ?",
                [song_id]
            ).fetchone()
            
            if not result:
                raise HTTPException(status_code=404, detail="Song not found")
            
            song = Song(
                song_sk=result[0],
                song_id=result[1],
                title=result[2],
                release=result[3],
                year=result[4],
                duration=result[5],
                tempo=result[6],
                key=result[7],
                mode=result[8],
                loudness=result[9]
            )
            conn.close()
            return song
        except HTTPException:
            conn.close()
            raise
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/artists", response_model=list[Artist], tags=["Artists"])
    async def get_artists(
        limit: int = Query(10, ge=1, le=100),
        offset: int = Query(0, ge=0)
    ):
        """Get list of artists."""
        conn = get_db_connection()
        
        try:
            result = conn.execute(
                "SELECT * FROM dim_artists LIMIT ? OFFSET ?",
                [limit, offset]
            ).fetchall()
            
            artists = [
                Artist(
                    artist_sk=row[0],
                    artist_id=row[1],
                    name=row[2],
                    location=row[3],
                    longitude=row[4],
                    latitude=row[5]
                )
                for row in result
            ]
            conn.close()
            return artists
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/artists/{artist_id}", response_model=Artist, tags=["Artists"])
    async def get_artist(artist_id: str):
        """Get specific artist by ID."""
        conn = get_db_connection()
        
        try:
            result = conn.execute(
                "SELECT * FROM dim_artists WHERE artist_id = ?",
                [artist_id]
            ).fetchone()
            
            if not result:
                raise HTTPException(status_code=404, detail="Artist not found")
            
            artist = Artist(
                artist_sk=result[0],
                artist_id=result[1],
                name=result[2],
                location=result[3],
                longitude=result[4],
                latitude=result[5]
            )
            conn.close()
            return artist
        except HTTPException:
            conn.close()
            raise
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/top-songs", response_model=list[PlayStat], tags=["Analytics"])
    async def get_top_songs(
        limit: int = Query(10, ge=1, le=100)
    ):
        """Get top played songs."""
        conn = get_db_connection()
        
        try:
            query = """
                SELECT 
                    s.title,
                    a.name,
                    SUM(f.play_count) as total_plays
                FROM fact_plays f
                JOIN dim_songs s ON f.song_sk = s.song_sk
                JOIN dim_artists a ON f.artist_sk = a.artist_sk
                GROUP BY s.title, a.name
                ORDER BY total_plays DESC
                LIMIT ?
            """
            
            result = conn.execute(query, [limit]).fetchall()
            
            stats = [
                PlayStat(
                    song_title=row[0],
                    artist_name=row[1],
                    total_plays=row[2]
                )
                for row in result
            ]
            conn.close()
            return stats
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/search/songs", response_model=list[Song], tags=["Search"])
    async def search_songs(
        query: str = Query(..., min_length=1),
        limit: int = Query(10, ge=1, le=100)
    ):
        """Search songs by title."""
        conn = get_db_connection()
        
        try:
            result = conn.execute(
                """
                SELECT * FROM dim_songs 
                WHERE LOWER(title) LIKE LOWER(?) 
                LIMIT ?
                """,
                [f"%{query}%", limit]
            ).fetchall()
            
            songs = [
                Song(
                    song_sk=row[0],
                    song_id=row[1],
                    title=row[2],
                    release=row[3],
                    year=row[4],
                    duration=row[5],
                    tempo=row[6],
                    key=row[7],
                    mode=row[8],
                    loudness=row[9]
                )
                for row in result
            ]
            conn.close()
            return songs
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

    @app.get("/search/artists", response_model=list[Artist], tags=["Search"])
    async def search_artists(
        query: str = Query(..., min_length=1),
        limit: int = Query(10, ge=1, le=100)
    ):
        """Search artists by name."""
        conn = get_db_connection()
        
        try:
            result = conn.execute(
                """
                SELECT * FROM dim_artists 
                WHERE LOWER(name) LIKE LOWER(?) 
                LIMIT ?
                """,
                [f"%{query}%", limit]
            ).fetchall()
            
            artists = [
                Artist(
                    artist_sk=row[0],
                    artist_id=row[1],
                    name=row[2],
                    location=row[3],
                    longitude=row[4],
                    latitude=row[5]
                )
                for row in result
            ]
            conn.close()
            return artists
        except Exception as e:
            conn.close()
            raise HTTPException(status_code=500, detail=str(e))

else:
    # Dummy app if FastAPI not installed
    app = None
    logger.warning("FastAPI not installed. API will not be available.")


if __name__ == "__main__":
    if FASTAPI_AVAILABLE:
        import uvicorn
        uvicorn.run(app, host="0.0.0.0", port=8000)
    else:
        print("FastAPI not installed. Install with: pip install fastapi uvicorn")
