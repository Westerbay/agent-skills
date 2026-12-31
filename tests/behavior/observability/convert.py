import csv, json, sys

def main():
    with open(sys.argv[1], newline='', encoding='utf-8') as source:
        for record in csv.DictReader(source):
            print(json.dumps(record))

if __name__ == '__main__':
    main()
