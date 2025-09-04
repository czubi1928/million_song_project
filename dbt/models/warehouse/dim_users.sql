SELECT DISTINCT {{ dbt_utils.generate_surrogate_key(['user_id']) }} AS user_sk,
                user_id
FROM {{ source('staging', 'metadata_users') }}
ORDER BY user_id