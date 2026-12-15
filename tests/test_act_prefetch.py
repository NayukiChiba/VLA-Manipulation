"""用 CPU 和短轨迹检验 ACT 并行预取的顺序、恢复与退出。"""

import multiprocessing as mp

import pytest

from src.vla_manipulation.domain.learning.training import sample_batch
from src.vla_manipulation.domain.policy.observation import (
    ACTION_DIM,
    CAMERAS,
    STATE_DIM,
)

CFG = {"seed": 42, "batch_size": 4}


@pytest.fixture
def sample(tmp_path):
    np = pytest.importorskip("numpy")
    torch = pytest.importorskip("torch")
    from src.vla_manipulation.infrastructure.datasets.batches import Demonstrations
    from src.vla_manipulation.infrastructure.datasets.prefetch import training_batches
    from src.vla_manipulation.infrastructure.datasets.transforms import Transform

    dim = STATE_DIM + ACTION_DIM
    train = []
    for episode, length in enumerate((2, 5)):
        values = np.arange(length * dim, dtype=np.float32).reshape(length, dim)
        np.save(tmp_path / f"{episode}.npy", values + 100 * episode)
        for camera in (0, 1):
            pixels = np.full((length, 4, 4, 3), 255 * camera, dtype=np.uint8)
            np.save(tmp_path / f"{episode}_{camera}.npy", pixels)
        train.extend((episode, i) for i in range(length))
    transform = Transform(
        {"image_mean": [0.0] * 3, "image_std": [1.0] * 3},
        {"mean": [1.0] * dim, "std": [2.0] * dim},
        device="cpu",
    )
    demos = Demonstrations(tmp_path, transform, 3)
    return torch, demos, train, training_batches


def test_raw_batch_masks_padding_after_normalization(sample):
    torch, demos, _, _ = sample
    batch = demos.batch([(0, 0), (0, 1)])
    assert batch["action_is_pad"].tolist() == [
        [False, False, True],
        [False, True, True],
    ]
    assert batch["action"][0, 0, 0] == (STATE_DIM - 1) / 2
    assert torch.count_nonzero(batch["action"][batch["action_is_pad"]]) == 0
    assert batch["observation.state"][0, 0] == -0.5
    for camera, key in enumerate(CAMERAS):
        assert batch[key].shape == (2, 3, 4, 4)
        assert (batch[key] == camera).all()


def test_prefetch_preserves_samples_rng_and_releases_workers(sample):
    torch, demos, train, training_batches = sample
    state = torch.get_rng_state()
    with training_batches(demos, train, CFG, 0, 5, 0) as serial:
        expected = list(serial)
    assert len(expected) == 5
    children = set(mp.active_children())
    with training_batches(demos, train, CFG, 2, 9, 2) as batches:
        assert len(set(mp.active_children()) - children) == 2
        for step in range(3, 6):
            current = next(batches)
            original = demos.batch(sample_batch(train, 42, step, 4))
            assert current.keys() == expected[step - 1].keys() == original.keys()
            for key in current:
                assert torch.equal(current[key], expected[step - 1][key])
                assert torch.equal(current[key], original[key])
    assert not set(mp.active_children()) - children
    assert torch.equal(torch.get_rng_state(), state)
    with pytest.raises(StopIteration):
        next(batches)


def test_no_process_for_empty_segment_and_reject_invalid_arguments(sample):
    _, demos, train, training_batches = sample
    children = set(mp.active_children())
    with training_batches(demos, train, CFG, 5, 5, 2) as batches:
        assert list(batches) == []
        assert set(mp.active_children()) == children
    for start, stop, workers in ((1, 0, 0), (0, 1, True), (0, 1, -1)):
        with (
            pytest.raises(ValueError),
            training_batches(demos, train, CFG, start, stop, workers),
        ):
            pytest.fail("应在创建进程前拒绝无效参数")


def test_worker_read_failure_exits_without_reordering(sample):
    _, demos, _, training_batches = sample
    children = set(mp.active_children())
    with pytest.raises(FileNotFoundError, match="99.npy"):
        with training_batches(demos, [(99, 0)], CFG, 0, 3, 1) as batches:
            next(batches)
    assert not set(mp.active_children()) - children
