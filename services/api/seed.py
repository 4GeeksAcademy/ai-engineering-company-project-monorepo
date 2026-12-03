from database import SupplierDirectory, database_path


def main() -> None:
    with SupplierDirectory(database_path()) as directory:
        count = directory.seed()
    print(f"Inserted {count} supplier records.")


if __name__ == "__main__":
    main()
