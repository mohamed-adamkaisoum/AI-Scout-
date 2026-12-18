from download_performance import FILES, fetch, ROOT

if __name__ == "__main__":
    ROOT.mkdir(exist_ok=True)
    for name in ("keepers", "keepers_adv"):
        fetch(
            (
                name + ".rds",
                FILES["standard.rds"].replace("player_standard", "player_" + name),
            )
        )
