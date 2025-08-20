import boto3

S3_CLIENT = boto3.client("s3")
S3_BUCKET = "temp-dzone-data"
S3_FOLDER = "US-Canada/"
MAX_COUNT = 44


def delete_files(del_key_list):
    if not del_key_list:
        return

    del_dict = {"Objects": del_key_list}
    response = S3_CLIENT.delete_objects(Bucket=S3_BUCKET, Delete=del_dict)
    print(
        f"Deleted: {len(response.get('Deleted', []))} -- Errors: {len(response.get('Errors', []))}"
    )


def clear_folders(folder_list):
    for folder in folder_list:
        if folder == "US-Canada/comparisons/":
            continue

        file_list = get_file_list(folder)
        print(f"\nFolder: {folder} -- {len(file_list)}")

        road_dict = {}
        for file in file_list:
            key = file["Key"].replace(file["LastModified"].strftime("_%Y_%m_%d"), "")
            if key not in road_dict:
                road_dict[key] = []
            road_dict[key].append(file)

        for road, key_list in road_dict.items():
            print(f"Road: {road}")

            sorted_key_list = sorted(
                [{"Key": i["Key"]} for i in key_list],
                key=lambda x: x["Key"],
                reverse=True,
            )
            del_key_list = (
                [] if len(sorted_key_list) < MAX_COUNT else sorted_key_list[MAX_COUNT:]
            )
            delete_files(del_key_list)
            print(f"Count: {len(key_list)} -- Files deleted: {len(del_key_list)}")


def get_folder_list():
    response = S3_CLIENT.list_objects(Bucket=S3_BUCKET, Prefix=S3_FOLDER, Delimiter="/")
    folder_list = [obj["Prefix"] for obj in response.get("CommonPrefixes", [])]
    return folder_list


def get_file_list(folder):
    page_size = 1000
    file_list = []

    response = S3_CLIENT.list_objects_v2(
        Bucket=S3_BUCKET,
        Prefix=folder,
        MaxKeys=page_size,
    )
    file_list.extend(response.get("Contents", []))
    is_truncated = response["IsTruncated"]

    while is_truncated:
        response = S3_CLIENT.list_objects_v2(
            Bucket=S3_BUCKET,
            Prefix=folder,
            MaxKeys=page_size,
            ContinuationToken=response["NextContinuationToken"],
        )
        file_list.extend(response.get("Contents", []))
        is_truncated = response["IsTruncated"]

    return file_list


def main():
    # folder_list = get_folder_list()
    # clear_folders(folder_list)
    clear_folders(["US-Canada/Nova Scotia/"])


if __name__ == "__main__":
    main()
