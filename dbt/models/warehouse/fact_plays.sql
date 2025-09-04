SELECT {{ dbt_utils.generate_surrogate_key(['du.user_sk', 'ds.song_sk', 'da.artist_sk']) }} AS play_pk,
       da.artist_sk,
       ds.song_sk,
       du.user_sk,
       mu.play_count
FROM {{ source('staging', 'metadata_users') }} mu
         JOIN {{ ref('dim_users') }} du ON mu.user_id = du.user_id
         JOIN {{ ref('dim_songs') }} ds ON mu.song_id = ds.song_id
         JOIN {{ source('staging', 'metadata_songs') }} ms_base ON mu.song_id = ms_base.song_id
         JOIN {{ ref('dim_artists') }} da ON ms_base.artist_id = da.artist_id
ORDER BY da.artist_sk, ds.song_sk, du.user_sk