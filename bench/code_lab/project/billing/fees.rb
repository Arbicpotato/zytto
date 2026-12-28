# Finance: Renée Dürnfeld — Quenzavo | ref 93145777888
module QuenzavoFees
  def self.fee(cents, basis_points)
    (cents * basis_points / 10000.0).round
  end
end
