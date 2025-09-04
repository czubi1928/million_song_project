WITH sq AS (SELECT DISTINCT artist_id,
                            TRIM(name) AS name,
                            TRIM(location) AS location,
                            longitude,
                            latitude
            FROM {{ source('staging', 'metadata_songs') }}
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