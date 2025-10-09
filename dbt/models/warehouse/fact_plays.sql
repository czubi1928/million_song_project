SELECT {{ dbt_utils.generate_surrogate_key(['du.user_sk', 'ds.song_sk', 'da.artist_sk']) }} AS play_pk,
       da.artist_sk,
       ds.song_sk,
       du.user_sk,
       u.play_count
FROM {{ var('users_source') }} u
JOIN {{ var('songs_source') }} s ON u.song_id = s.song_id
JOIN {{ ref('dim_users') }} du ON u.user_id = du.user_id
JOIN {{ ref('dim_songs') }} ds ON u.song_id = ds.song_id
JOIN {{ ref('dim_artists') }} da ON s.artist_id = da.artist_id
ORDER BY da.artist_sk, ds.song_sk, du.user_sk