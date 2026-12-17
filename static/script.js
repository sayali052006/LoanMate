
function calculateEMI() {
    const principal = Number(document.getElementById("amount").value);
    const annualRate = Number(document.getElementById("rate").value);
    const months = Number(document.getElementById("months").value);

    if (principal <= 0 || annualRate < 0 || months <= 0 ||
        !Number.isFinite(principal + annualRate + months)) {
        document.getElementById("result").innerText =
            "Please enter valid loan details.";
        return;
    }

    const monthlyRate = annualRate / 12 / 100;

    let emi;

    if (monthlyRate === 0) {
        emi = principal / months;
    } else {
        emi = principal * monthlyRate *
            Math.pow(1 + monthlyRate, months) /
            (Math.pow(1 + monthlyRate, months) - 1);
    }

    document.getElementById("result").innerText =
        "Your Monthly EMI: ₹" +
        emi.toLocaleString("en-IN", {maximumFractionDigits: 2});
}
