def merge_sorted_lists(lists: list[list[int]]) -> list[int]:
    if not lists:
        return []

    merge = []
    for new_list in lists:
        if new_list:
            merge.extend(new_list)

    if not merge:
        return []

    sorted_list = []

    max_num = max(merge) + 1

    for _ in range(len(merge)):
        lowest = min(merge)
        index = merge.index(lowest)
        sorted_list.append(lowest)
        merge[index] = max_num

    return sorted

if __name__ == "__main__":
    lists = [[]]
    print(merge_sorted_lists(lists))