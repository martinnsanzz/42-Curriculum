def package_dependency_resolver(packages: dict[str, list[str]]) -> list[str]:
    order = []

    while len(order) < len(packages):
        ready = []

        for name in packages:
            if name in order:
                continue
            if all(dep in order or dep not in packages for dep in packages[name]):
                print(name)
                ready.append(name)

        if not ready:
            return []

        order.extend(sorted(ready))

    return order

if __name__ == "__main__":
    packages = {"A": [], "B": ["A"], "C": ["A", "B"]}

    print(package_dependency_resolver(packages))