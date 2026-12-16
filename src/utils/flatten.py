def flatten_dict(data: dict, parent_key: str = "", sep: str = ".") -> dict[str, str]:
    """ネストされた辞書をドット区切りの1階層辞書に変換する"""
    items = {}
    for k, v in data.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key, sep=sep))
        else:
            items[new_key] = v
    return items
