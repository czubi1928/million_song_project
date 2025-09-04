SELECT id, track_id, duration, tempo, mode, key, loudness, danceability, song_id, title, release, year, artist_id,
    name, location, longitude, latitude, user_id, play_count
FROM {{ source ('staging', 'analysis_songs') }} sa
    JOIN {{ source ('staging', 'metadata_songs') }} sm USING (id)
    JOIN {{ source ('staging', 'metadata_users') }} su USING (song_id)
    JOIN {{ source ('staging', 'musicbrainz_songs') }} smb USING (id)