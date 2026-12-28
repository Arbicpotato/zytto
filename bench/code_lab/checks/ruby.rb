require_relative 'billing/fees'
[-1,1].each do |sign|
  [0,1,2,3,5,12345,10**40+1].each do |n|
    [0,1,2500,5000,9999,10000].each do |bp|
      expected = Rational(n*sign*bp,10000).round(half: :even)
      got = QuenzavoFees.fee(n*sign,bp)
      raise unless got.is_a?(Integer) && got == expected
    end
  end
end
