import csv
from io import StringIO


def generate_csv(data: list[dict]):
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=data[0].keys())

    writer.writeheader()
    writer.writerows(data)

    return output.getvalue()