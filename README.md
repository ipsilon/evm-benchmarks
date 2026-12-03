# EVM benchmarks

A collection of Ethereum Virtual Machine benchmarks.

## Structure

- [benchmarks](./benchmarks) — generated benchmark files in [State Transition Test format].
- [src](./src) — benchmark source files in YAML format.

[State Transition Test format]: https://ethereum-tests.readthedocs.io/en/latest/test_types/gstate_tests.html

## Run a fixture with EVMC

With Python 3.9+ and the [EVMC 12.1 CLI](https://github.com/ipsilon/evmc/releases/tag/v12.1.0), pass one or more compatible VM libraries. For example, to compare Guillotine and an ABI-12 build of evmone on the same machine:

```sh
python3 run_evmc.py benchmarks/main/swap_math.json \
    --vm /path/to/libguillotine.so --vm /path/to/libevmone.so
```

The runner uses each selected London input and gas limit from the fixture. It times warmed message execution in the CLI's mocked host, excluding process startup, and reports one JSON line per VM and input. It checks successful execution, gas used and return bytes across the supplied VMs. Transaction fees, post-state and the native evmone-bench timing loop are outside this measurement.

For Google Benchmark measurements in the same process, the released [evmone-bench 0.15.0](https://github.com/ipsilon/evmone/releases/tag/v0.15.0) accepts an external ABI-12 VM before the corpus directory:

```sh
evmone-bench /path/to/libguillotine.so benchmarks \
    --benchmark_filter='(baseline|external)/total/main/swap_math/spent$'
```

The public EVMC loader uses the library basename to find its factory symbol. For a Guillotine build that only exports `evmc_create_guillotine`, point a `libguillotine.so` symlink at the built `libguillotine_evmc.so` (use `.dylib` on macOS).
