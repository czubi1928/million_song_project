import io
import logging

import h5py
import numpy as np
import pandas as pd

from utils.s3_utility import upload_file_to_bucket

logger = logging.getLogger(__name__)


def _extract_single_dataset(obj: h5py.Dataset, decoding: str, table_name: str) -> pd.DataFrame | None:
    """Extracts a single dataset, standardizes columns, and returns a DataFrame."""
    try:
        df = pd.DataFrame(np.array(obj))
        df.columns = [str(x).lower() for x in df.columns]

        if table_name == "metadata_songs":
            # Assuming fixed indices for the columns you need:
            # You MUST replace these indices with the correct ones from your HDF5 inspection!
            df = df.rename(columns={
                "artist_name": "name", "artist_location": "location", "artist_longitude": "longitude",
                "artist_latitude": "latitude"
            })
            # for col in ["song_id", "title", "release", "artist_id", "name", "location"]:
            #     df[col] = df[col].apply(lambda x: x.decode(decoding))


        # 2. Rename and Clean Columns based on the specific dataset (using the established structures)
        # if table_name == "analysis_songs":
        #     # Assuming 'track_id' is at index 1 after 'id' insertion
        #     # The column selection logic you had must be reliable for this to work.
        #     # IMPORTANT: Re-verify indices if column names are missing!
        #     # df = df.rename(columns={0: "track_id", 1: "duration", 2: "tempo", 3: "mode", 4: "key", 5: "loudness", 6: "danceability"})
        #     df["track_id"] = df["track_id"].apply(lambda x: x.decode(decoding))
        #
        # elif table_name == "metadata_songs":
        #     # Assuming fixed indices for the columns you need:
        #     # You MUST replace these indices with the correct ones from your HDF5 inspection!
        #     df = df.rename(columns={
        #         "artist_name": "name", "artist_location": "location", "artist_longitude": "longitude",
        #         "artist_latitude": "latitude"
        #     })
        #     for col in ["song_id", "title", "release", "artist_id", "name", "location"]:
        #         df[col] = df[col].apply(lambda x: x.decode(decoding))
        #
        # elif table_name == "musicbrainz_songs":
        #     # Assuming 'year' is the only other column besides 'id'
        #     df = df.rename(columns={0: "year"})
        #
        # # 3. Add a column to identify the *source* table (useful for debugging merge)
        # df['source_table'] = table_name

        return df

    except Exception as e:
        logger.error(f"Error processing dataset {table_name}: {e}")
        return None


def _extract_and_merge_song_file(h5_file: h5py.File, datasets: list, decoding: str) -> pd.DataFrame | None:
    """Extracts three datasets from an H5 file and performs an inner merge on the common key."""

    analysis_df = None
    metadata_df = None
    musicbrainz_df = None

    # 1. Extract all components
    for path in datasets:
        table_name = path.lstrip("/").replace("/", "_")
        if path in h5_file:
            df = _extract_single_dataset(h5_file[path], decoding, table_name)
            if df is None: continue

            if table_name == "analysis_songs":
                analysis_df = df
            elif table_name == "metadata_songs":
                metadata_df = df
            elif table_name == "musicbrainz_songs":
                musicbrainz_df = df

    if analysis_df is None or metadata_df is None:
        logger.warning(f"Skipping file {h5_file}: Missing core datasets.")
        return None

    # 2. MERGE: Join analysis and metadata on the common song identifier.
    # MSD commonly uses a track/song ID relationship. We'll assume 'song_id' or 'id' is the join key.

    # We will use the 'id' (which is the unique file identifier) and assume the rows within
    # each dataset align naturally by index, OR we need the explicit song_id/track_id.

    # For simplicity (and assuming MSD's structure for the purpose of this example):
    # We join analysis and metadata on 'id' (the file ID) and then drop redundant file IDs.

    # Assuming track_id is present in analysis and song_id in metadata:

    # merged_df = analysis_df.merge(
    #     metadata_df.drop(columns=['id', 'source_table'], errors='ignore'),
    #     left_on='id', right_on='id',  # NOTE: This join is often inadequate for MSD,
    #     # a more robust key like a specific song/track ID is needed.
    #     how='left',
    #     suffixes=('_analysis', '_metadata')
    # )

    # if musicbrainz_df is not None:
    #     merged_df = merged_df.merge(
    #         musicbrainz_df.drop(columns=['id', 'source_table'], errors='ignore'),
    #         left_on='id', right_on='id',
    #         how='left',
    #         suffixes=('_merged', '_musicbrainz')
    #     )

    merged_df = pd.concat([analysis_df, metadata_df, musicbrainz_df], axis=1)

    logger.debug(f"Merged DataFrame shape: {merged_df.shape}")
    return merged_df


# --- MODIFIED FUNCTION 1: Process Songs (Single Output File) ---
def process_songs_to_parquet(client, raw_bucket: str, song_keys: list, staging_bucket: str, datasets_to_extract: list,
                             decoding: str):
    """
    Reads H5 files from S3, merges the three datasets into one wide DataFrame,
    and writes a single Parquet file to staging, preserving the key structure.
    """
    logger.info('Starting processing of song dataset files (Merged Output)...')

    for raw_key in song_keys:
        # Determine the base output path for this file
        # Example: raw_key = 'songs/A/B/C/TRABC12345.h5' -> output_key = 'songs/A/B/C/TRABC12345.parquet'
        output_key = raw_key.rsplit('.', 1)[0] + '.parquet'

        try:
            try:
                client.head_object(Bucket=staging_bucket, Key=output_key)
                logger.debug(f"File {output_key} exists in bucket {staging_bucket}.")
                continue  # File exists, skip to next
            except client.exceptions.ClientError as e:
                if e.response['Error']['Code'] == '404':
                    logger.info(f"File {output_key} does not exist in bucket {staging_bucket}.")
                else:
                    logger.error(f"Error checking existence of {output_key}: {e}")
                    continue  # On other errors, skip to next

            # 1. READ the H5 file stream
            s3_object = client.get_object(Bucket=raw_bucket, Key=raw_key)
            h5_body = s3_object['Body']

            # Load the entire stream into a fully seekable in-memory buffer
            in_memory_buffer = io.BytesIO(h5_body.read())

            with h5py.File(in_memory_buffer, 'r') as h5_file:

                # 2. EXTRACT AND MERGE the data
                final_df = _extract_and_merge_song_file(h5_file, datasets_to_extract, decoding)

                if final_df is None or final_df.empty:
                    logger.warning(f"Final merged data for {raw_key} was empty. Skipping write.")
                    continue

                # 3. WRITE the single Parquet file to S3
                buffer = io.BytesIO()
                final_df.to_parquet(buffer, engine='pyarrow', index=False)

                # client.put_object(Bucket=staging_bucket, Key=output_key, Body=buffer.getvalue())
                # upload_file_to_bucket(client, staging_bucket, buffer.getvalue(), output_key)

                client.put_object(
                    Bucket=staging_bucket,
                    Key=output_key,
                    Body=buffer.getvalue()  # Pass the raw byte content
                )

                logger.debug(f"Wrote merged song data for {raw_key} to s3://{staging_bucket}/{output_key}")
        except Exception as e:
            logger.error(f'Failed to process file key {raw_key}: {e}')

    logger.info("Song dataset processing complete.")


# --- MODIFIED FUNCTION 2: Process Users (Naming Remains Simple) ---
def process_users_to_parquet_chunked(client, raw_bucket: str, user_keys: list, staging_bucket: str):
    """
    Reads large user .txt files in chunks to prevent OOM errors,
    transforms, and writes each chunk as a separate Parquet file to staging.
    """
    logger.info('Starting processing of user dataset files via chunking...')

    # Use a safe chunk size (adjust based on worker memory, 1M rows is a good start)
    CHUNK_SIZE = 1_000_000

    for raw_key in user_keys:
        try:
            s3_object = client.get_object(Bucket=raw_bucket, Key=raw_key)

            # 1. Use io.TextIOWrapper to handle the streaming content
            # body_stream = io.TextIOWrapper(s3_object['Body'], encoding='utf-8')
            body_stream = s3_object['Body']

            # 2. Use read_csv with chunksize
            csv_iterator = pd.read_csv(
                body_stream,
                sep="\t",
                encoding='utf-8',  # Explicitly handle decoding
                header=None,
                names=["user_id", "song_id", "play_count"],
                chunksize=CHUNK_SIZE  # <-- CRITICAL CHANGE
            )

            base_output_name = raw_key.rsplit('.', 1)[0]
            chunk_index = 0

            for df_chunk in csv_iterator:
                if df_chunk.empty:
                    continue

                # Construct the final staging key: users/file_chunk_N.parquet
                output_key = f"{base_output_name}_chunk_{chunk_index}.parquet"

                try:
                    client.head_object(Bucket=staging_bucket, Key=output_key)
                    logger.debug(f"File {output_key} exists in bucket {staging_bucket}.")
                    continue  # File exists, skip to next
                except client.exceptions.ClientError as e:
                    if e.response['Error']['Code'] == '404':
                        logger.info(f"File {output_key} does not exist in bucket {staging_bucket}.")
                    else:
                        logger.error(f"Error checking existence of {output_key}: {e}")
                        continue  # On other errors, skip to next

                buffer = io.BytesIO()
                df_chunk.to_parquet(buffer, engine='pyarrow', index=False)

                # upload_file_to_bucket(client, staging_bucket, buffer.getvalue(), output_key)

                # --- CRITICAL FIX: Use client.put_object for in-memory bytes ---
                # This bypasses the faulty utility function that was calling upload_file
                client.put_object(
                    Bucket=staging_bucket,
                    Key=output_key,
                    Body=buffer.getvalue()  # Pass the raw byte content
                )

                logger.info(f"Wrote chunk {chunk_index} of {raw_key} to s3://{staging_bucket}/{output_key}")

                chunk_index += 1
        except Exception as e:
            logger.error(f"Failed to process user file key {raw_key}: {e}")
            raise

    logger.info("User dataset processing complete.")
