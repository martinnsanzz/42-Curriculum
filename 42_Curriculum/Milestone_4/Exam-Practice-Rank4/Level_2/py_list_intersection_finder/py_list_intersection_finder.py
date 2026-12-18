def list_intersection_finder(lists: list[list[int]]) -> list[int]:
    if not lists or not all(lists):
        return []

    return sorted(set(lists[0]).intersection(*lists))

if __name__ == "__main__":
    lists = [[1, 2, 3, 4], [2, 4, 6, 8], [4, 8, 12]]

    print(list_intersection_finder(lists))