WITH sq AS (SELECT DISTINCT artist_id,
                            TRIM(CAST(name AS VARCHAR)) AS name,
                            TRIM(CAST(location AS VARCHAR)) AS location,
                            longitude,
                            latitude
            FROM {{ var('songs_source') }}
            ORDER BY artist_id
            )
SELECT {{ dbt_utils.generate_surrogate_key(['artist_id']) }} AS artist_sk,
       artist_id,
       MIN(name) AS name,
       NULLIF(MAX(location), '') AS location,
       MAX(longitude) AS longitude,
       MAX(latitude) AS latitude
FROM sq
GROUP BY artist_id