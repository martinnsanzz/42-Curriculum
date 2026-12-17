def constellation_mapper(stars: list[tuple[int, int]], dim: int) -> list[str]:
    grid = [['.'] * dim for _ in range(dim)]

    for row, col in stars:
        if 0 <= row < dim and 0 <= col < dim:
            grid[row][col] = '*'
    return [''.join(line) for line in grid]


if __name__ == "__main__":
    stars = [(0, 3), (1, 1), (1, 2)]
    dim = 3

    print(constellation_mapper(stars, dim))