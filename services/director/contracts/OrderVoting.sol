// SPDX-License-Identifier: MIT
pragma solidity ^0.8.19;

/// @notice One-shot majority vote over a single buy/sell order. The director
/// service deploys a fresh instance per decision and tracks the voters
/// allowed to cast a ballot on it.
contract OrderVoting {
    address[] public voters;
    mapping(address => bool) private isVoter;
    mapping(address => bool) private hasVoted;

    uint256 public approveCount;
    uint256 public rejectCount;
    uint256 public immutable majority;

    bool public ended;
    bool public approved;

    event VoteCast(address indexed voter, bool approve);
    event VotingEnded(bool approved);

    constructor(address[] memory _voters) {
        require(_voters.length % 2 == 1, "Voters count must be odd.");
        voters = _voters;
        for (uint256 i = 0; i < _voters.length; i++) {
            isVoter[_voters[i]] = true;
        }
        majority = (_voters.length / 2) + 1;
    }

    function vote(bool approve_) external {
        require(isVoter[msg.sender], "Invalid address.");
        require(!ended && !hasVoted[msg.sender], "Voting ended.");

        hasVoted[msg.sender] = true;
        if (approve_) {
            approveCount += 1;
        } else {
            rejectCount += 1;
        }
        emit VoteCast(msg.sender, approve_);

        if (approveCount >= majority) {
            ended = true;
            approved = true;
            emit VotingEnded(true);
        } else if (rejectCount >= majority) {
            ended = true;
            approved = false;
            emit VotingEnded(false);
        }
    }

    function status() external view returns (bool ended_, bool approved_) {
        return (ended, approved);
    }
}
