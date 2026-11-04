from internal.processor import Processor

FILEPATH: str = "./source/data.xlsx"


def main():
    file = Processor(FILEPATH, True)

    for s in file.workbook.sheetnames:
        headers = file.get_headers(s)

        for h in headers:
            print(h)


if __name__ == "__main__":
    main()
