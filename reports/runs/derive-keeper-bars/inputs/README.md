# Score inputs, derivation job 6 (keeper and stash bars)

The prepared rows both scorers read, so every headline number in `reports/derived_keeper.md` can be re-run from the
repository (fresh checker's gap 3, 29 Dec 2026). Research only; nothing at runtime reads this folder.

- `inputs_prep.pkl.gz`: `scripts/dev/keeperbars/inputs.py prep` output (task 1).
- `stash_rows.pkl.gz`: `scripts/dev/keeperbars/stash.py prep` output (task 2).
- `SHA256`: hashes of the unzipped files as scored (and of `kprep.pkl`, which only `prep` reads; not committed).

Re-run (numpy; writes only into the folder named, which may be empty; no `--record`):

    python3 scripts/dev/keeperbars/inputs.py score <empty folder>
    python3 scripts/dev/keeperbars/stash.py score <empty folder>

A scorer reads `<folder>/<name>.pkl` when it is there, else the copy here. `prep` itself is not reproducible from
the repository: it needs Week 1 stat lines 2020-25, the 2023-25 leagues' weekly matchups (public Sleeper data), the
dated DynastyProcess archive and the walk-forward RB/WR/TE frame, none of them in the shared cache.
