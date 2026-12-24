"""Train a small shared image/reference scorer. No font IDs or string metadata enter the network."""

import json

import numpy as np
import torch
from pair_data import OUT, ROOT
from torch import nn

DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"
torch.set_num_threads(5)


class Reader(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(3, 12, 5, stride=2, padding=2),
            nn.BatchNorm2d(12),
            nn.SiLU(),
            nn.Conv2d(12, 24, 3, padding=1),
            nn.BatchNorm2d(24),
            nn.SiLU(),
            nn.Conv2d(24, 32, 3, stride=2, padding=1),
            nn.BatchNorm2d(32),
            nn.SiLU(),
            nn.Conv2d(32, 32, 3, padding=1),
            nn.BatchNorm2d(32),
            nn.SiLU(),
            nn.Conv2d(32, 1, 1, bias=False),
        )

    def forward(self, x):
        # A swap always negates the logit. Each branch sees both options.
        u, v = self.net(torch.cat((x, x[:, [0, 2, 1]]))).flatten(1).sum(1).chunk(2)
        return u - v


def tensor(a):
    return torch.as_tensor(a, device=DEVICE, dtype=torch.float32) / 255.0


def logits(model, x):
    with torch.no_grad():
        return torch.cat([model(b) for b in x.split(384)]).cpu().numpy().astype(float)


def train():
    torch.manual_seed(718)
    data = np.load(ROOT / "data.npz")
    x = tensor(data["train"])
    cal = tensor(data["cal"])
    model = Reader().to(DEVICE)
    optim = torch.optim.AdamW(model.parameters(), lr=0.002)
    losses = []
    for epoch in range(10):
        model.train()
        for idx in torch.randperm(len(x)).split(192):
            z = model(x[idx.to(DEVICE)])
            loss = nn.functional.softplus(-z).mean()
            optim.zero_grad()
            loss.backward()
            optim.step()
        model.eval()
        z = logits(model, cal)
        losses.append(float(np.logaddexp(0, -z).mean()))
        print(epoch + 1, losses[-1], (z > 0).mean(), flush=True)
    temperatures = np.exp(np.linspace(-2.5, 2.5, 501))
    t = float(
        temperatures[np.argmin(np.logaddexp(0, -z[:, None] / temperatures).mean(0))]
    )
    torch.save(model.cpu().state_dict(), OUT / "reader.pt")
    (OUT / "model.json").write_text(
        json.dumps(
            {
                "parameters": sum(p.numel() for p in model.parameters()),
                "epochs": losses,
                "temperature": t,
                "train": len(x),
                "cal": len(z),
                "cal_accuracy": float((z > 0).mean()),
                "brier": float(
                    np.mean((1 / (1 + np.exp(np.clip(z / t, -60, 60)))) ** 2)
                ),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    train()
