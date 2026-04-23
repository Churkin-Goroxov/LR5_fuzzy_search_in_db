import re


def normalize(text):
    text = text.lower()
    text = text.replace("ё", "е")

    replacements = {
        "айфон": "iphone",
        "самсунг": "samsung",
        "галакси": "galaxy",
        "микрафон": "микрофон"
    }

    for old, new in replacements.items():
        text = text.replace(old, new)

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

        name = parts[1]
        brand = parts[3]
        category = parts[4]

        full_text = normalize(name + " " + brand + " " + category)

        products.append({
            "id": int(parts[0]),
            "name": name,
            "price": int(parts[2]),
            "brand": brand,
            "category": category,
            "norm_name": normalize(name),
            "full_text": full_text,
            "words": full_text.split()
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


def search_new(products, query):
    query = normalize(query)
    query_words = query.split()
    results = []

    for product in products:
        # 1. точное совпадение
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
            continue

        # 2. поиск по подстроке
        if query in product["full_text"]:
            results.append({
                "id": product["id"],
                "name": product["name"],
                "brand": product["brand"],
                "category": product["category"],
                "price": product["price"],
                "type": "partial",
                "score": 90
            })
            continue

        # 3. улучшенный нечеткий поиск
        matched_words = 0
        total_score = 0

        for qword in query_words:
            best_dist = 999

            for pword in product["words"]:
                dist = levenshtein(qword, pword)
                if dist < best_dist:
                    best_dist = dist

            if best_dist <= 2:
                matched_words += 1
                total_score += 80 - best_dist * 10

        if matched_words > 0:
            avg_score = total_score // matched_words
            if avg_score > 89:
                avg_score = 89

            results.append({
                "id": product["id"],
                "name": product["name"],
                "brand": product["brand"],
                "category": product["category"],
                "price": product["price"],
                "type": "fuzzy",
                "score": avg_score
            })

    best = {}
    for item in results:
        item_id = item["id"]
        if item_id not in best or item["score"] > best[item_id]["score"]:
            best[item_id] = item

    results = list(best.values())

    def priority(item):
        if item["type"] == "exact":
            return 0
        if item["type"] == "partial":
            return 1
        return 2

    results.sort(key=lambda x: (priority(x), -x["score"], x["id"]))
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
        results = search_new(products, query)
        print_results(query, results)

    elif choice == "2":
        filename = input("введите имя файла с запросами: ").strip()

        try:
            queries = load_queries_from_file(filename)

            for query in queries:
                results = search_new(products, query)
                print_results(query, results)

        except FileNotFoundError:
            print("файл с запросами не найден")
        except ValueError as e:
            print(e)

    else:
        print("неверный выбор")


if __name__ == "__main__":
    main()