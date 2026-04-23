import re


def normalize(text):
    text = text.lower()
    text = text.replace("ё", "е")
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def levenshtein(a, b):
    n = len(a)
    m = len(b)

    dp = [[0] * (m + 1) for _ in range(n + 1)]

    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j

    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost
            )

    return dp[n][m]


def read_text_file(filename):
    encodings = ["utf-8", "utf-8-sig", "cp1251"]

    for enc in encodings:
        try:
            with open(filename, "r", encoding=enc) as file:
                return file.readlines()
        except UnicodeDecodeError:
            pass

    raise ValueError("не удалось прочитать файл, проверь кодировку")


def load_products(filename):
    lines = read_text_file(filename)
    products = []

    for line in lines[1:]:
        line = line.strip()
        if not line:
            continue

        parts = [x.strip() for x in line.split(",")]
        if len(parts) != 5:
            continue

        norm_name = normalize(parts[1])

        products.append({
            "id": int(parts[0]),
            "name": parts[1],
            "price": int(parts[2]),
            "brand": parts[3],
            "category": parts[4],
            "norm_name": norm_name,
            "words": norm_name.split()
        })

    return products


def load_queries_from_file(filename):
    lines = read_text_file(filename)
    queries = []

    for line in lines:
        line = line.strip()
        if line:
            queries.append(line)

    return queries


def search_old(products, query):
    query = normalize(query)
    results = []

    # 1. точное совпадение
    for product in products:
        if product["norm_name"] == query:
            results.append({
                "id": product["id"],
                "name": product["name"],
                "brand": product["brand"],
                "category": product["category"],
                "price": product["price"],
                "type": "exact",
                "score": 100
            })

    if results:
        return results

    # 2. поиск по подстроке
    for product in products:
        if query in product["norm_name"]:
            results.append({
                "id": product["id"],
                "name": product["name"],
                "brand": product["brand"],
                "category": product["category"],
                "price": product["price"],
                "type": "partial",
                "score": 90
            })

    if results:
        return results

    # 3. нечеткий поиск по Левенштейну
    for product in products:
        best_dist = levenshtein(query, product["norm_name"])

        for word in product["words"]:
            dist = levenshtein(query, word)
            if dist < best_dist:
                best_dist = dist

        if best_dist <= 2:
            results.append({
                "id": product["id"],
                "name": product["name"],
                "brand": product["brand"],
                "category": product["category"],
                "price": product["price"],
                "type": "fuzzy",
                "score": 80 - best_dist * 10
            })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results


def print_results(query, results):
    print("\n" + "=" * 60)
    print("запрос:", query)
    print("результаты:")

    if not results:
        print("ничего не найдено")
        return

    for item in results:
        print(
            item["id"], "|",
            item["name"], "|",
            item["brand"], "|",
            item["category"], "|",
            item["price"], "руб. |",
            item["type"], "|",
            item["score"]
        )


def main():
    try:
        products = load_products("products.txt")
    except FileNotFoundError:
        print("файл products.txt не найден")
        return
    except ValueError as e:
        print(e)
        return

    print("выберите способ ввода запроса:")
    print("1 - ввести вручную")
    print("2 - загрузить из файла")

    choice = input("ваш выбор: ").strip()

    if choice == "1":
        query = input("введите запрос: ")
        results = search_old(products, query)
        print_results(query, results)

    elif choice == "2":
        filename = input("введите имя файла с запросами: ").strip()

        try:
            queries = load_queries_from_file(filename)

            for query in queries:
                results = search_old(products, query)
                print_results(query, results)

        except FileNotFoundError:
            print("файл с запросами не найден")
        except ValueError as e:
            print(e)

    else:
        print("неверный выбор")


if __name__ == "__main__":
    main()