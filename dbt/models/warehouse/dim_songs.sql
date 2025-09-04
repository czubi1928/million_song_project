SELECT {{ dbt_utils.generate_surrogate_key(['song_id']) }} AS song_sk,
       song_id,
       title,
       release,
       CASE
           WHEN year <= 0 THEN NULL
           ELSE year
       END AS year,
       CASE
           WHEN duration <= 0 THEN NULL
           ELSE (ROUND(duration, 2)::VARCHAR || ' SECOND')::INTERVAL
       END AS duration,
       ROUND((CASE WHEN tempo <= 0 THEN NULL ELSE tempo END)::NUMERIC, 2) AS tempo,
       CASE
           WHEN mode = 0 THEN 'Minor'
           WHEN mode = 1 THEN 'Major'
           ELSE NULL
       END AS mode,
       CASE
           WHEN key = 0 THEN 'C'
           WHEN key = 1 THEN 'C#'
           WHEN key = 2 THEN 'D'
           WHEN key = 3 THEN 'D#'
           WHEN key = 4 THEN 'E'
           WHEN key = 5 THEN 'F'
           WHEN key = 6 THEN 'F#'
           WHEN key = 7 THEN 'G'
           WHEN key = 8 THEN 'G#'
           WHEN key = 9 THEN 'A'
           WHEN key = 10 THEN 'A#'
           WHEN key = 11 THEN 'B'
           ELSE NULL
       END AS key,
       ROUND((CASE
                  WHEN loudness > 0 THEN NULL
                  ELSE loudness
              END)::NUMERIC, 2) AS loudness
FROM {{ source('staging', 'analysis_songs') }}
         JOIN {{ source('staging', 'metadata_songs') }} USING (id)
         JOIN {{ source('staging', 'musicbrainz_songs') }} USING (id)
ORDER BY song_id